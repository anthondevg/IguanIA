import { Fragment } from "react";
import { FileText, UserRound, PencilLine, Check, Plus } from "lucide-react";
import { money } from "../../shared/money";
import { PdfLink } from "./PdfLink";
import { QuoteLine } from "./QuoteLine";
import type { QuoteEditor } from "./useQuote";
import { SuggestAlias, type Product } from "../catalog";
type Props = {
  editor: QuoteEditor;
  busy: boolean;
  visible: Product[];
  query: string;
  setQuery: (query: string) => void;
  openCatalog: () => void;
};
export function QuotePanel({
  editor,
  busy,
  visible,
  query,
  setQuery,
  openCatalog,
}: Props) {
  const {
    draft,
    edit,
    updateLine,
    pendingIndex,
    total,
    approve,
    findProduct,
    pickerIndex,
    setPickerIndex,
    chooseProduct,
  } = editor;
  const { approved, lines, customer } = draft;
  return (
    <section>
      <div className="row">
        <h2>
          <FileText /> Presupuesto
        </h2>
        <span className={pendingIndex >= 0 ? "status warn" : "status"}>
          {approved
            ? "Aprobado"
            : pendingIndex >= 0
              ? "Por aclarar"
              : "Borrador"}
        </span>
      </div>
      <label className="customer">
        <UserRound />
        <input
          placeholder="Cliente de mostrador"
          aria-label="Cliente"
          maxLength={100}
          value={customer}
          onChange={(e) => edit({ customer: e.target.value })}
        />
        <PencilLine />
      </label>
      <div className="line head">
        <span>Producto</span>
        <span>Cantidad</span>
        <span>Importe</span>
      </div>

      {lines.map((line, index) => {
        const product = findProduct(line.sku);
        return (
          <Fragment key={index}>
            <QuoteLine
              line={line}
              product={product}
              onPick={() => {
                setPickerIndex(index);
                setQuery("");
              }}
              onQuantity={(qty) => updateLine(index, { qty })}
              onRemove={() =>
                edit({
                  lines: lines.filter((_, position) => position !== index),
                })
              }
            />
            {!approved && product && line.options.length === 0 && (
              <SuggestAlias
                key={line.raw + product.sku}
                raw={line.raw}
                product={product}
              />
            )}
          </Fragment>
        );
      })}
      {pickerIndex >= 0 ? (
        <div className="picker">
          <div className="row">
            <input
              autoFocus
              placeholder="Buscar producto"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
            <button onClick={() => setPickerIndex(-1)}>Cerrar</button>
          </div>
          {visible.slice(0, 20).map((product) => (
            <button
              className="option"
              key={product.sku}
              onClick={() => chooseProduct(product)}
            >
              {product.name} · {product.sku}
            </button>
          ))}
        </div>
      ) : (
        <button
          className="add"
          onClick={() => {
            setQuery("");
            openCatalog();
          }}
        >
          <Plus />
          Agregar producto
        </button>
      )}
      <div className="row total">
        <b>{pendingIndex >= 0 ? "Subtotal parcial" : "Total"} · USD</b>
        <strong>{money(total)}</strong>
      </div>
      <small>
        {pendingIndex >= 0
          ? "Las líneas sin resolver quedan fuera del subtotal."
          : approved
            ? "Los cambios crearán un nuevo borrador."
            : "Precios de catálogo · Disponibilidad por confirmar"}
      </small>
      {approved ? (
        <PdfLink id={approved} />
      ) : (
        <button
          className="primary full"
          disabled={busy || pendingIndex >= 0 || !lines.length}
          onClick={approve}
        >
          <Check />
          Aprobar y generar PDF
        </button>
      )}
    </section>
  );
}
