import { useState } from "react";
import type { SugerenciaCatalogo } from "./api";
import type { QuoteEditor } from "./useQuote";
import { money } from "../../shared/money";

type Props = { materiales: SugerenciaCatalogo[]; editor: QuoteEditor };

export function AiReview({ materiales, editor }: Props) {
  const [cantidades, setCantidades] = useState(() =>
    materiales.map((material) => material.cantidad?.toString() ?? ""),
  );
  const [referencias, setReferencias] = useState(() =>
    materiales.map(() => ""),
  );
  const valid = cantidades.every(
    (value) =>
      /^\d+$/.test(value) && Number(value) > 0 && Number(value) <= 9999,
  );
  function accept() {
    if (!valid) return;
    editor.acceptSuggestions(
      materiales.map((material, index) => ({
        raw: material.fragmento,
        qty: Number(cantidades[index]),
        options: material.opciones,
        sku: referencias[index],
        alias: material.alias,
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
      <blockquote>{editor.ai.variables?.texto}</blockquote>
      {editor.ai.data?.busquedas.length ? (
        <details className="consultas-iggy" open>
          <summary>
            Consultas de Iggy · {editor.ai.data.turnos} llamadas al modelo
          </summary>
          <ol>
            {editor.ai.data.busquedas.map(
              ({ consulta, referencias, modo, lexicos, semanticos }, index) => (
                <li key={index}>
                  <b>{consulta}</b> →{" "}
                  {referencias.join(", ") || "Sin coincidencias"}
                  {modo === "hibrida" ? (
                    <details>
                      <summary>Búsqueda híbrida · Ver rankings</summary>
                      <small>
                        Palabras · {lexicos.join(", ") || "Sin coincidencias"}
                      </small>
                      <small>
                        Embeddings ·{" "}
                        {semanticos.join(", ") || "Sin coincidencias"}
                      </small>
                      <small>
                        Fusión RRF ·{" "}
                        {referencias.join(", ") || "Sin coincidencias"}
                      </small>
                    </details>
                  ) : (
                    <small>
                      {modo === "local"
                        ? "Búsqueda local"
                        : modo === "sku"
                          ? "Código exacto"
                          : "Nombre local aprobado"}
                    </small>
                  )}
                </li>
              ),
            )}
          </ol>
          <small>
            El catálogo aporta las referencias y los precios. Confirma la
            alternativa adecuada.
          </small>
        </details>
      ) : null}
      {materiales.map((material, index) => (
        <fieldset key={index}>
          <legend>{material.producto}</legend>
          <small>“{material.fragmento}”</small>
          <p>
            {[
              material.unidad,
              material.diametro && material.diametro + "″",
              material.uso,
            ]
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
              value={cantidades[index]}
              onChange={(event) =>
                setCantidades(
                  cantidades.map((value, i) =>
                    index === i ? event.target.value : value,
                  ),
                )
              }
            />
          </label>
          <label>
            Referencia del catálogo
            <select
              value={referencias[index]}
              onChange={(event) =>
                setReferencias(
                  referencias.map((value, i) =>
                    index === i ? event.target.value : value,
                  ),
                )
              }
            >
              <option value="">
                {material.opciones.length
                  ? "Elegir después"
                  : "Buscar manualmente en el borrador"}
              </option>
              {material.opciones.map((sku) => {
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
          {material.uso && (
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
