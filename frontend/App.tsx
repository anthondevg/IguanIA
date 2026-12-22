import { useEffect, useState } from "react";
import { MessageSquareText, Package, Files, Store, Plus } from "lucide-react";
import { Iggy } from "./Iggy";
import { api } from "./api";
import type { Product, SavedQuote } from "./models";
import { History } from "./quotes/History";
import { Catalog } from "./catalog/Catalog";
import { Assistant } from "./quotes/Assistant";
import { QuotePanel } from "./quotes/QuotePanel";
import { useQuote } from "./quotes/useQuote";

const pages = {
  quote: { label: "Cotización", icon: MessageSquareText },
  catalog: { label: "Catálogo", icon: Package },
  history: { label: "Historial", icon: Files },
};
type Page = keyof typeof pages;

export function App() {
  const [page, setPage] = useState<Page>("quote");
  const [products, setProducts] = useState<Product[]>([]);
  const [history, setHistory] = useState<SavedQuote[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [query, setQuery] = useState("");
  const [preview, setPreview] = useState<Product[]>([]);
  const editor = useQuote(products, history, setHistory, run);
  const { approved, lines } = editor.draft;
  const visible = products.filter((product) =>
    (product.name + " " + product.sku)
      .toLowerCase()
      .includes(query.toLowerCase()),
  );

  async function run(task: () => Promise<void>) {
    setBusy(true);
    setError("");
    try {
      await task();
    } catch (error) {
      setError(
        error instanceof Error
          ? error.message
          : "No se pudo completar la operación.",
      );
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    run(async () => {
      const [catalog, quotes] = await Promise.all([
        api.catalog(),
        api.history(),
      ]);
      setProducts(catalog);
      setHistory(quotes);
      if (approved && !quotes.some((quote) => quote.id === approved))
        editor.edit({});
    });
  }, []);

  function navigate(next: Page) {
    setPage(next);
    editor.setPickerIndex(-1);
    setQuery("");
  }

  function start() {
    if (!approved && lines.length && !confirm("¿Descartar el borrador actual?"))
      return;
    editor.reset();
    navigate("quote");
    setError("");
  }

  function duplicate(quote: SavedQuote) {
    if (!approved && lines.length && !confirm("¿Reemplazar borrador?")) return;
    editor.duplicate(quote);
    navigate("quote");
  }

  function saveProducts(rows: Product[]) {
    run(async () => {
      setProducts(await api.saveProducts(rows));
      setPreview([]);
      setQuery("");
      if (approved) editor.reset();
    });
  }
  const quoteTitle = approved
    ? "Cotización #" + String(approved).padStart(4, "0")
    : "Nueva cotización";
  return (
    <>
      <header>
        <div className="brand">
          <Iggy />
          Iguan<span>IA</span>
        </div>
        <nav>
          {(Object.keys(pages) as Page[]).map((key) => {
            const { label, icon: Icon } = pages[key];
            return (
              <button
                key={key}
                aria-pressed={page === key}
                onClick={() => navigate(key)}
              >
                <Icon />
                {label}
              </button>
            );
          })}
        </nav>
        <div className="shop">
          <Store /> Ferretería El Llano
        </div>
      </header>
      <main>
        <div className="bar">
          <div>
            <small>ESPACIO DE VENTAS &nbsp; / &nbsp; LOCAL</small>

            <h1>{page === "quote" ? quoteTitle : pages[page].label}</h1>
          </div>
          <button disabled={busy} className="primary" onClick={start}>
            <Plus />
            Nueva
          </button>
        </div>
        {error && <p role="alert">{error}</p>}

        <div inert={busy} aria-busy={busy}>
          {page === "quote" && (
            <div className="grid">
              <Assistant
                editor={editor}
                busy={busy}
                onReview={() => {
                  editor.reviewManually();
                  setQuery("");
                }}
              />
              <QuotePanel
                editor={editor}
                busy={busy}
                visible={visible}
                query={query}
                setQuery={setQuery}
                openCatalog={() => navigate("catalog")}
              />
            </div>
          )}
          {page === "catalog" && (
            <Catalog
              products={products}
              visible={visible}
              busy={busy}
              query={query}
              setQuery={setQuery}
              preview={preview}
              onCancel={() => setPreview([])}
              onUpload={(file) =>
                run(async () => setPreview(await api.preview(file)))
              }
              onSave={saveProducts}
              onChoose={(product) => {
                editor.chooseProduct(product);
                navigate("quote");
              }}
            />
          )}
          {page === "history" && (
            <History history={history} onDuplicate={duplicate} />
          )}
        </div>
        <footer>
          Ferretería El Llano · Datos de prueba locales · Solo USD
        </footer>
      </main>
    </>
  );
}
