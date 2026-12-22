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
