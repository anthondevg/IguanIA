import type { FormEvent } from "react";
import { Plus, Upload, Search } from "lucide-react";
import { money } from "../../shared/money";
import type { Product } from "./models";
type Props = {
  busy: boolean;
  query: string;
  setQuery: (query: string) => void;
  visible: Product[];
  products: Product[];
  preview: Product[];
  onUpload: (file: File) => void;
  onCancel: () => void;
  onSave: (rows: Product[]) => void;
  onChoose: (product: Product) => void;
};
export function Catalog({
  busy,
  query,
  setQuery,
  visible,
  products,
  preview,
  onUpload,
  onCancel,
  onSave,
  onChoose,
}: Props) {
  const hasProduct = (sku: string) =>
    products.some((product) => product.sku === sku);

  function saveManualProduct(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const sku = String(form.get("sku")).toUpperCase();
    if (!hasProduct(sku) || confirm("¿Actualizar " + sku + "?"))
      onSave([
        {
          sku,
          name: String(form.get("name")),
          cents: Math.round(Number(form.get("price")) * 100),
        },
      ]);
  }

  return (
    <section>
      <div className="row">
        <label className="customer">
          <Search />
          <input
            placeholder="Buscar por nombre o SKU"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </label>
        <label className="primary">
          <Upload />
          Importar Excel o CSV
          <input
            hidden
            disabled={busy}
            type="file"
            accept=".xlsx,.csv"
            onChange={(e) => {
              if (e.target.files?.[0]) onUpload(e.target.files[0]);
              e.target.value = "";
            }}
          />
        </label>
      </div>
      <small>
        Columnas requeridas · SKU, Nombre y Precio en USD. Los códigos repetidos
        actualizan el catálogo.
      </small>
      {!!preview.length && (
        <div className="preview">
          <h2>Vista previa · {preview.length} productos</h2>
          <div className="picker">
            {preview.map((product) => (
              <p key={product.sku}>
                {product.sku} · {product.name} · {money(product.cents)}{" "}
                {hasProduct(product.sku) ? " (actualización)" : ""}
              </p>
            ))}
          </div>
          <button
            className="primary"
            disabled={busy}
            onClick={() => onSave(preview)}
          >
            Confirmar importación
          </button>
          <button onClick={() => onCancel()}>Cancelar</button>
        </div>
      )}
      <form className="manual" onSubmit={saveManualProduct}>
        <input required name="sku" placeholder="SKU" />
        <input required name="name" placeholder="Nombre del producto" />
        <input
          name="price"
          required
          type="number"
          min=".01"
          step=".01"
          placeholder="USD"
        />
        <button disabled={busy}>
          <Plus />
          Guardar producto
        </button>
      </form>
      {visible.map((product) => (
        <div className="row entry" key={product.sku}>
          <div>
            {product.name}
            <small>{product.sku}</small>
          </div>
          <button onClick={() => onChoose(product)}>
            {money(product.cents)} <Plus />
          </button>
        </div>
      ))}
      {!visible.length && "Sin coincidencias"}
    </section>
  );
}
