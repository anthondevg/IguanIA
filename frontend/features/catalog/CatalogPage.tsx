import { useMutation } from "@tanstack/react-query";
import { z } from "zod";
import { request } from "../../shared/http";
import { Vocabulary } from "./Vocabulary";
import type { useCatalogEditor } from "./useCatalogEditor";
import { Catalog } from "./Catalog";
import { filterProducts, type Product } from "./models";

type Props = {
  products: Product[];
  editor: ReturnType<typeof useCatalogEditor>;
  onChoose: (product: Product) => void;
};
export function CatalogPage({ products, onChoose, editor }: Props) {
  const { preview, save, query, setQuery } = editor;
  const error = save.error ?? preview.error;
  return (
    <>
      {error && <p role="alert">{error.message}</p>}
      <Vocabulary />
      <IndiceBusqueda />
      <Catalog
        products={products}
        query={query}
        setQuery={setQuery}
        visible={filterProducts(products, query)}
        busy={preview.isPending || save.isPending}
        preview={preview.data ?? []}
        onCancel={() => {
          preview.reset();
          save.reset();
        }}
        onUpload={(file) => {
          save.reset();
          preview.mutate(file);
        }}
        onSave={(rows) => save.mutate(rows)}
        onChoose={onChoose}
      />
    </>
  );
}

function IndiceBusqueda() {
  const indice = useMutation({
    mutationFn: () =>
      request(
        "ai/indexar",
        z.object({ actualizados: z.int(), total: z.int() }),
        { confirmar: true },
      ),
    retry: false,
  });
  return (
    <details className="vocabulary">
      <summary>Búsqueda híbrida · Índice de productos</summary>
      <p>
        Actualiza después de importar o renombrar productos. Solo los nombres
        nuevos o modificados y su vocabulario de búsqueda se envían a OpenAI
        para crear embeddings. Puede generar costes. Los precios se mantienen en
        la tienda.
      </p>
      <button
        className="primary"
        disabled={indice.isPending}
        onClick={() => indice.mutate()}
      >
        Actualizar índice con OpenAI
      </button>
      {indice.data && (
        <p role="status">
          {indice.data.total} productos en el índice ·{" "}
          {indice.data.actualizados} vectores actualizados
        </p>
      )}
      {indice.error && <p role="alert">{indice.error.message}</p>}
    </details>
  );
}
