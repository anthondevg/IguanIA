import { useState } from "react";
import type { Suggestion } from "./api";
import type { QuoteEditor } from "./useQuote";
import { money } from "../../shared/money";

type Props = { items: Suggestion[]; editor: QuoteEditor };

export function AiReview({ items, editor }: Props) {
  const [quantities, setQuantities] = useState(() =>
    items.map((item) => item.quantity?.toString() ?? ""),
  );
  const [choices, setChoices] = useState(() => items.map(() => ""));
  const valid = quantities.every(
    (value) =>
      /^\d+$/.test(value) && Number(value) > 0 && Number(value) <= 9999,
  );
  function accept() {
    if (!valid) return;
    editor.acceptSuggestions(
      items.map((item, index) => ({
        raw: item.source,
        qty: Number(quantities[index]),
        options: item.options,
        sku: choices[index],
        alias: item.alias,
      })),
    );
  }
  return (
    <div className="ai-review">
      <h2>Revisa lo que entendió Iggy</h2>
      <p>
        Compara con tu pedido. Confirma cada cantidad y verifica el uso y la
        medida antes de elegir una referencia.
      </p>
      <blockquote>{editor.ai.variables}</blockquote>
      {items.map((item, index) => (
        <fieldset key={index}>
          <legend>{item.product}</legend>
          <small>“{item.source}”</small>
          <p>
            {[item.unit, item.diameter && item.diameter + "″", item.usage]
              .filter(Boolean)
              .join(" · ")}
          </p>
          <label>
            Cantidad
            <input
              type="number"
              min="1"
              max="9999"
              step="1"
              required
              placeholder="Por confirmar"
              value={quantities[index]}
              onChange={(event) =>
                setQuantities(
                  quantities.map((value, i) =>
                    index === i ? event.target.value : value,
                  ),
                )
              }
            />
          </label>
          <label>
            Referencia del catálogo
            <select
              value={choices[index]}
              onChange={(event) =>
                setChoices(
                  choices.map((value, i) =>
                    index === i ? event.target.value : value,
                  ),
                )
              }
            >
              <option value="">
                {item.options.length
                  ? "Elegir después"
                  : "Buscar manualmente en el borrador"}
              </option>
              {item.options.map((sku) => {
                const product = editor.findProduct(sku);
                return (
                  product && (
                    <option key={sku} value={sku}>
                      {sku} · {product.name} · {money(product.cents)}
                    </option>
                  )
                );
              })}
            </select>
          </label>
          {item.usage && (
            <small>Confirma la compatibilidad técnica con el proveedor.</small>
          )}
        </fieldset>
      ))}
      <button className="primary" disabled={!valid} onClick={accept}>
        Añadir al borrador
      </button>
      <button onClick={() => editor.ai.reset()}>Volver al mensaje</button>
    </div>
  );
}
