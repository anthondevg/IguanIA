import { useEffect, useRef } from "react";
import { ArrowUp, ChevronRight, CircleHelp, UserRound } from "lucide-react";
import { AiReview } from "./AiReview";
import { Search, Sparkles } from "lucide-react";
import { Iggy } from "../../shared/Iggy";
import { money } from "../../shared/money";
import type { QuoteEditor } from "./useQuote";
const example =
  "Necesito 5 sacos de cemento, 3 cabillas de media, 2 tubos de PVC y un galón de pintura blanca.";

const pedidosDePrueba = [
  [
    "Plomería · medidas",
    "Necesito 2 tubos de PVC de media y 4 codos de tres cuartos a 90 grados.",
  ],
  [
    "Herramientas · material",
    "Dame 2 brocas para concreto de 8 mm y una broca para madera de 6 mm.",
  ],
  [
    "Electricidad · variantes",
    "Cotízame 4 bombillos LED de 12 W de luz cálida y 2 de 12 W de luz fría.",
  ],
  [
    "Lenguaje cotidiano",
    "¿Tienes algo para sellar las roscas de las tuberías? Necesito dos rollos.",
  ],
  [
    "Pedido ambiguo",
    "Quiero un martillo y pintura blanca. ¿Qué opciones tienes?",
  ],
  [
    "Pedido con varios productos",
    "Cotiza un taladro inalámbrico, un par de guantes de cuero y unas gafas de protección.",
  ],
  ["Producto fuera del catálogo", "Necesito una cortadora láser industrial."],
];

type Props = { editor: QuoteEditor; busy: boolean; onReview: () => void };
export function Assistant({ editor, busy, onReview }: Props) {
  const {
    draft,
    text,
    setText,
    send,
    question,
    pendingIndex,
    updateLine,
    findProduct,
  } = editor;
  const { messages, lines, approved, review } = draft;
  const thread = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const container = thread.current;
    if (container)
      container.scrollTop =
        container.querySelector<HTMLElement>(".answer")?.offsetTop ??
        container.scrollHeight;
  }, [messages.length, pendingIndex, review, approved]);
  return (
    <section className="chat">
      <div className="row">
        <div className="who">
          <span className="mascot">
            <Iggy />
          </span>
          <div>
            <b>Iggy</b>
            <small>Asistente de cotizaciones</small>
          </div>
        </div>
        <button
          title="Cómo pedir"
          aria-label="Cómo pedir"
          onClick={() =>
            alert(
              "Separa los productos con comas o saltos de línea. Indica primero la cantidad. Si hay varias opciones, responde con el SKU, de media o tres cuartos. Para corregir, edita las líneas del presupuesto.",
            )
          }
        >
          <CircleHelp />
        </button>
      </div>
      {editor.ai.data ? (
        <AiReview materiales={editor.ai.data.materiales} editor={editor} />
      ) : (
        <>
          <div className="thread" ref={thread}>
            {messages.length === 0 ? (
              <>
                <h2>¿Qué vamos a cotizar?</h2>
                <p>
                  Pega la lista de tu cliente o escribe cantidades y productos.
                  Revisaremos las medidas pendientes.
                </p>
                <button
                  className="sample"
                  disabled={busy}
                  onClick={() => send(example)}
                >
                  <small>PROBAR CON UN EJEMPLO</small>
                  {example}
                  <ChevronRight />
                </button>
              </>
            ) : (
              messages.map((value, i) => (
                <div className="bubble" key={i}>
                  {value}
                </div>
              ))
            )}
            {lines.length > 0 && (
              <div className="answer" aria-live="polite">
                {approved ? (
                  "Presupuesto aprobado. Ya puedes abrir el PDF."
                ) : review ? (
                  "Revisión manual activada. Elige la referencia correcta en la cotización."
                ) : question ? (
                  <>
                    <b>
                      {question.options.length
                        ? "¿Cuál necesitas?"
                        : "¿Qué referencia corresponde?"}
                    </b>
                    <p>“{question.raw}”</p>
                    {question.options.length > 0 && (
                      <small>
                        Elige una opción o escribe su código o medida.
                      </small>
                    )}
                    {question.options.map((sku) => {
                      const product = findProduct(sku);
                      if (!product) return null;
                      return (
                        <button
                          className="option"
                          key={sku}
                          onClick={() => updateLine(pendingIndex, { sku })}
                        >
                          {product.name} · {sku} <b>{money(product.cents)}</b>
                        </button>
                      );
                    })}
                    <button onClick={onReview}>
                      <UserRound />
                      Revisar manualmente
                    </button>
                  </>
                ) : (
                  "Todas las líneas tienen producto. Verifica referencias y cantidades antes de aprobar."
                )}
              </div>
            )}
          </div>
          {!question && (
            <select
              className="demo-orders"
              aria-label="Cargar pedido de prueba"
              disabled={busy}
              value={
                pedidosDePrueba.some(([, pedido]) => pedido === text)
                  ? text
                  : ""
              }
              onChange={(event) => {
                if (
                  text.trim() &&
                  !pedidosDePrueba.some(([, pedido]) => pedido === text) &&
                  !window.confirm(
                    "¿Reemplazar el mensaje escrito por el ejemplo?",
                  )
                )
                  return;
                setText(event.target.value);
              }}
            >
              <option value="" disabled>
                Cargar pedido de prueba…
              </option>
              {pedidosDePrueba.map(([nombre, pedido]) => (
                <option key={nombre} value={pedido}>
                  {nombre}
                </option>
              ))}
            </select>
          )}
          <form
            className="compose"
            onSubmit={(e) => {
              e.preventDefault();
              send(text);
            }}
          >
            <textarea
              maxLength={2500}
              aria-label="Lista de productos"
              value={text}
              onChange={(e) => setText(e.target.value)}
              onKeyDown={(e) => {
                if (!busy && e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  send(text);
                }
              }}
              placeholder={
                question?.options.length
                  ? "Responde con una medida o un SKU…"
                  : "Ej. 2 tubos de PVC, 4 codos…"
              }
            />
            <button
              className="primary"
              title="Agregar con reglas locales (Enter)"
              aria-label="Agregar lista"
              disabled={busy || !text.trim()}
            >
              <ArrowUp />
            </button>
          </form>
          <div className="ai-action">
            <button
              disabled={busy || !text.trim()}
              onClick={() => editor.interpret(false)}
            >
              <Sparkles />
              {editor.ai.isPending && !editor.ai.variables?.conCatalogo
                ? "Interpretando…"
                : "Interpretar con IA"}
            </button>
            <button
              disabled={busy || !text.trim()}
              onClick={() => editor.interpret(true)}
            >
              <Search />
              {editor.ai.isPending && editor.ai.variables?.conCatalogo
                ? "Consultando catálogo…"
                : "Consultar catálogo con IA"}
            </button>
            <small>
              Ambos modos de IA envían el mensaje a OpenAI. Consultar catálogo
              también envía consultas para generar embeddings y comparte nombres
              y códigos candidatos. Omite datos personales. Enter usa reglas
              locales.
            </small>
          </div>
        </>
      )}
    </section>
  );
}
