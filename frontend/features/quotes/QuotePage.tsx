import { useState } from "react";
import { filterProducts, type Product } from "../catalog";
import { Assistant } from "./Assistant";
import { QuotePanel } from "./QuotePanel";
import type { QuoteEditor } from "./useQuote";

type Props = {
  editor: QuoteEditor;
  products: Product[];
  busy: boolean;
  openCatalog: () => void;
};

export function QuotePage({ editor, products, busy, openCatalog }: Props) {
  const [query, setQuery] = useState("");
  return (
    <>
      {editor.error && <p role="alert">{editor.error.message}</p>}
      <div className="grid">
        <Assistant
          editor={editor}
          busy={busy}
          onReview={() => {
            editor.reviewManually();
            setQuery("");
          }}
        />
        <div className="quote-review-panel" inert={!!editor.ai.data}>
          <QuotePanel
            editor={editor}
            busy={busy}
            visible={filterProducts(products, query)}
            query={query}
            setQuery={setQuery}
            openCatalog={openCatalog}
          />
        </div>
      </div>
    </>
  );
}
