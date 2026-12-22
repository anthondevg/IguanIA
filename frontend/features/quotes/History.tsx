import { RotateCcw } from "lucide-react";
import { PdfLink } from "./PdfLink";
import { money } from "../../shared/money";
import type { SavedQuote } from "./models";
type Props = {
  history: SavedQuote[];
  onDuplicate: (quote: SavedQuote) => void;
};
export function History({ history, onDuplicate }: Props) {
  return (
    <section>
      {!history.length && "Las cotizaciones aprobadas aparecerán aquí."}
      {history.map((quote) => (
        <div className="row entry" key={quote.id}>
          <div>
            <b>
              #{quote.id} · {quote.customer}
            </b>
            <small>
              {quote.created.replace("T", " ")} · {money(quote.total)}
            </small>
          </div>
          <div className="row">
            <button onClick={() => onDuplicate(quote)}>
              <RotateCcw />
              Duplicar a precios actuales
            </button>
            <PdfLink id={quote.id} />
          </div>
        </div>
      ))}
    </section>
  );
}
