import { useState, useEffect } from "react";
import type { Draft, Product, Line, SavedQuote, RunTask } from "../models";
import { api } from "../api";
import { emptyDraft, loadDraft, saveDraft, summarize } from "./draft";

export function useQuote(
  products: Product[],
  history: SavedQuote[],
  setHistory: (quotes: SavedQuote[]) => void,
  run: RunTask,
) {
  const [draft, setDraft] = useState(loadDraft);
  const [text, setText] = useState("");
  const [pickerIndex, setPickerIndex] = useState(-1);
  const { lines, customer, messages, approved } = draft;
  // Una cotización aprobada conserva sus precios. Al editar se vuelve al catálogo actual.
  const snapshot = history.find((quote) => quote.id === approved);
  const summary = summarize(draft, snapshot?.items ?? products);

  useEffect(() => {
    saveDraft(draft);
  }, [draft]);

  function edit(changes: Partial<Draft>) {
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
    setDraft(emptyDraft);
    setText("");
    setPickerIndex(-1);
  }

  function send(value: string) {
    if (!value.trim()) return;
    run(async () => {
      const parsed = await api.parse(value);
      edit({ lines: [...lines, ...parsed], messages: [...messages, value] });
      setText("");
    });
  }

  function approve() {
    run(async () => {
      const items = lines.map(({ sku, qty }) => {
        const product = summary.findProduct(sku);
        if (!product)
          throw new Error("Elige una referencia para cada producto.");
        return { sku, qty, cents: product.cents };
      });
      const id = await api.approve({ customer, items });
      setDraft({ ...draft, approved: id });
      setHistory(await api.history());
    });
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
