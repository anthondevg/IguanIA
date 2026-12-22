import {
  useMutation,
  useQuery,
  useQueryClient,
  queryOptions,
} from "@tanstack/react-query";
import { z } from "zod";
import { useState } from "react";
import { BookOpen } from "lucide-react";
import { request } from "../../shared/http";
import type { Product } from "./models";

const vocabulary = z.array(
  z.object({
    id: z.int(),
    phrase: z.string(),
    sku: z.string(),
    product_name: z.string(),
    approved: z.boolean(),
    changed: z.boolean(),
  }),
);
const aliases = queryOptions({
  queryKey: ["aliases"],
  queryFn: () => request("aliases", vocabulary),
});

function useVocabularyChange() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ path, body }: { path: string; body: unknown }) =>
      request(path, vocabulary, body),
    onSuccess(rows) {
      client.setQueryData(aliases.queryKey, rows);
    },
  });
}

export function SuggestAlias({
  raw,
  product,
}: {
  raw: string;
  product: Product;
}) {
  const [term, setTerm] = useState(
    raw.replace(
      /^(?:(?:quiero|necesito|dame|cotiza|por|favor|\d+|un|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez)\s+)+/i,
      "",
    ),
  );
  const change = useVocabularyChange();
  if (change.isSuccess)
    return (
      <small role="status">
        Propuesta guardada. Revísala en Catálogo → Vocabulario local.
      </small>
    );
  return (
    <details className="suggestion">
      <summary>Proponer nombre local para {product.sku}</summary>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          change.mutate({
            path: "aliases",
            body: { phrase: term.trim(), sku: product.sku },
          });
        }}
      >
        <label>
          Nombre local de {product.name}
          <input
            aria-label="Nombre local"
            value={term}
            onChange={(event) => setTerm(event.target.value)}
            maxLength={100}
            required
          />
        </label>
        <small>
          Guarda solo el nombre del producto. Omite cantidades y datos de
          clientes.
        </small>
        <button className="primary" disabled={!term.trim() || change.isPending}>
          Enviar a revisión
        </button>
        {change.error && <p role="alert">{change.error.message}</p>}
      </form>
    </details>
  );
}

export function Vocabulary() {
  const { data = [], error, isPending } = useQuery(aliases);
  const change = useVocabularyChange();
  const pending = data.filter((row) => !row.approved || row.changed).length;
  function review(id: number, action: "approve" | "remove") {
    change.mutate({ path: "aliases/" + id, body: { action } });
  }
  return (
    <details className="vocabulary">
      <summary>
        <BookOpen /> Vocabulario local{" "}
        <span>
          {pending ? pending + " por revisar" : data.length + " términos"}
        </span>
      </summary>
      <p>
        Iggy reconoce los nombres aprobados en próximos pedidos. Si falta un
        producto al cotizar, elige su referencia manualmente y propón el nombre
        que usó tu cliente.
      </p>
      {isPending && <small>Cargando términos…</small>}
      {(error || change.error) && (
        <p role="alert">{(error ?? change.error)?.message}</p>
      )}
      {data.map((row) => (
        <div key={row.id} className="term">
          <div>
            <b>{row.phrase}</b> → {row.product_name} · {row.sku}
            <small>
              {row.changed
                ? "En pausa. Cambió el producto. Quita el término y vuelve a proponerlo."
                : row.approved
                  ? "Aprobado"
                  : "Pendiente de revisión"}
            </small>
          </div>
          <div>
            {!row.changed && !row.approved && (
              <button
                className="primary"
                onClick={() => review(row.id, "approve")}
              >
                Aprobar término
              </button>
            )}
            <button
              onClick={() => {
                if (confirm("¿Quitar «" + row.phrase + "» del vocabulario?"))
                  review(row.id, "remove");
              }}
            >
              Quitar
            </button>
          </div>
        </div>
      ))}
    </details>
  );
}
