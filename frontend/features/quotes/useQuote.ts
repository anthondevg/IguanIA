import { clarify } from "./clarification";
import { useEffect, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ApiError } from "../../shared/http";
import { catalogQuery, type Product } from "../catalog";
import {
  analizarPedido,
  approveQuote,
  historyQuery,
  parseRequest,
} from "./api";
import { buildApproval, emptyDraft, summarize } from "./draft";
import { loadDraft, saveDraft } from "./storage";
import type { Draft, Line, SavedQuote } from "./models";

export function useQuote(products: Product[], history: SavedQuote[]) {
  const client = useQueryClient();
  const [storageFailed, setStorageFailed] = useState(false);
  const [draft, setDraft] = useState(() => {
    // Comprobar el ID solo al restaurar. Una aprobación nueva puede llegar antes que el historial.
    const saved = loadDraft();
    if (
      saved.approved &&
      !history.some((quote) => quote.id === saved.approved)
    ) {
      return { ...saved, approved: 0, review: false };
    }
    return saved;
  });
  const [clarificationError, setClarificationError] = useState<Error | null>(
    null,
  );
  const [text, setText] = useState("");
  const [pickerIndex, setPickerIndex] = useState(-1);
  const { lines, messages, approved } = draft;
  // Una cotización aprobada conserva sus precios. Al editar se vuelve al catálogo actual.
  const snapshot = history.find((quote) => quote.id === approved);
  const summary = summarize(draft, snapshot?.items ?? products);

  useEffect(() => {
    setStorageFailed(!saveDraft(draft));
  }, [draft]);

  const parse = useMutation({
    mutationFn: parseRequest,
    onSuccess(parsed, value) {
      edit({ lines: [...lines, ...parsed], messages: [...messages, value] });
      setText("");
    },
  });

  const ai = useMutation({ mutationFn: analizarPedido, retry: false });
  function acceptSuggestions(rows: Line[]) {
    if (!ai.variables) return;
    edit({
      lines: [...lines, ...rows],
      messages: [...messages, ai.variables.texto],
    });
    setText("");
  }

  const approval = useMutation({
    mutationFn: () => approveQuote(buildApproval(draft, summary.findProduct)),
    async onSuccess(id) {
      setDraft((current) => ({ ...current, approved: id }));
      await client.invalidateQueries({ queryKey: historyQuery.queryKey });
    },
    onError(error) {
      if (error instanceof ApiError && error.status === 422)
        return client.invalidateQueries({ queryKey: catalogQuery.queryKey });
    },
  });

  function clearErrors() {
    ai.reset();
    setClarificationError(null);
    parse.reset();
    approval.reset();
  }
  function edit(changes: Partial<Draft>) {
    clearErrors();
    setDraft((current) => ({
      ...current,
      ...changes,
      approved: 0,
      review: false,
    }));
    setPickerIndex(-1);
  }

  function updateLine(index: number, change: Partial<Line>) {
    edit({
      lines: lines.map((line, position) =>
        position === index ? { ...line, ...change } : line,
      ),
    });
  }

  function reset() {
    clearErrors();
    setDraft(emptyDraft);
    setText("");
    setPickerIndex(-1);
  }

  function send(value: string) {
    if (!value.trim() || parse.isPending) return;
    clearErrors();
    const answer = clarify(value, summary.question, summary.findProduct);
    if (answer === null) {
      parse.mutate(value);
      return;
    }
    if (!answer) {
      setClarificationError(
        new Error(
          "La medida no identifica una única opción. Elige una referencia de la lista.",
        ),
      );
      return;
    }
    edit({
      lines: lines.map((line, index) =>
        index === summary.pendingIndex ? { ...line, sku: answer } : line,
      ),
      messages: [...messages, value],
    });
    setText("");
  }
  function approve() {
    parse.reset();
    approval.mutate();
  }
  function chooseProduct(product: Product) {
    if (pickerIndex >= 0) updateLine(pickerIndex, { sku: product.sku });
    else
      edit({
        lines: [
          ...lines,
          {
            raw: product.name,
            qty: 1,
            options: [product.sku],
            sku: product.sku,
          },
        ],
      });
  }

  function duplicate(quote: SavedQuote) {
    edit({
      customer: quote.customer,
      messages: [],
      lines: quote.items.map(({ name, sku, qty }) => ({
        raw: name,
        sku,
        qty,
        options: [sku],
      })),
    });
  }

  function reviewManually() {
    setDraft({ ...draft, review: true });
    setPickerIndex(summary.pendingIndex);
  }

  return {
    draft,
    ai,
    acceptSuggestions,
    interpret: (conCatalogo: boolean) => {
      clearErrors();
      ai.mutate({ texto: text, conCatalogo });
    },
    error: ai.error ?? clarificationError ?? parse.error ?? approval.error,
    storageFailed,
    ...summary,
    text,
    setText,
    pickerIndex,
    setPickerIndex,
    edit,
    updateLine,
    reset,
    send,
    approve,
    chooseProduct,
    duplicate,
    reviewManually,
  };
}
export type QuoteEditor = ReturnType<typeof useQuote>;
