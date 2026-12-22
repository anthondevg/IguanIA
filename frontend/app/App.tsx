import { useEffect } from "react";
import { Plus } from "lucide-react";
import { useIsMutating, useQuery } from "@tanstack/react-query";
import {
  Navigate,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from "react-router";
import {
  catalogQuery,
  CatalogPage,
  useCatalogEditor,
  type Product,
} from "../features/catalog";
import {
  historyQuery,
  History,
  QuotePage,
  useQuote,
  type SavedQuote,
} from "../features/quotes";
import { Navigation } from "./Navigation";

export function App() {
  const catalog = useQuery(catalogQuery);
  const history = useQuery(historyQuery);
  const error = catalog.error ?? history.error;
  function retry() {
    if (catalog.isError) void catalog.refetch();
    if (history.isError) void history.refetch();
  }
  return (
    <>
      <Navigation />
      <main>
        {error && (
          <p role="alert">
            {error.message} <button onClick={retry}>Reintentar</button>
          </p>
        )}
        {catalog.data && history.data ? (
          <Workspace products={catalog.data} history={history.data} />
        ) : (
          !error && <p role="status">Cargando datos…</p>
        )}
        <footer>
          Ferretería El Llano · Datos de prueba locales · Solo USD
        </footer>
      </main>
    </>
  );
}

type Props = { products: Product[]; history: SavedQuote[] };

// El editor vive por encima de las rutas para conservar el borrador al navegar.
function Workspace({ products, history }: Props) {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const busy = useIsMutating() > 0;
  const catalogEditor = useCatalogEditor();
  const editor = useQuote(products, history);
  const { approved, lines } = editor.draft;
  const hasDraft = !approved && lines.length > 0;
  const quoteTitle = approved
    ? "Cotización #" + String(approved).padStart(4, "0")
    : "Nueva cotización";
  const { setPickerIndex } = editor;
  useEffect(() => {
    setPickerIndex(-1);
  }, [pathname, setPickerIndex]);

  function start() {
    if (hasDraft && !confirm("¿Descartar el borrador actual?")) return;
    editor.reset();
    navigate("/");
  }
  function duplicate(quote: SavedQuote) {
    if (hasDraft && !confirm("¿Reemplazar borrador?")) return;
    editor.duplicate(quote);
    navigate("/");
  }
  function choose(product: Product) {
    editor.chooseProduct(product);
    navigate("/");
  }

  return (
    <>
      <div className="bar">
        <div>
          <small>ESPACIO DE VENTAS &nbsp; / &nbsp; LOCAL</small>
          <h1>
            {pathname === "/catalogo"
              ? "Catálogo"
              : pathname === "/historial"
                ? "Historial"
                : quoteTitle}
          </h1>
        </div>
        <button disabled={busy} className="primary" onClick={start}>
          <Plus />
          Nueva
        </button>
      </div>
      {editor.storageFailed && (
        <p role="alert">
          El navegador no pudo guardar el borrador. Si recargas, se perderán los
          cambios.
        </p>
      )}
      <div inert={busy} aria-busy={busy}>
        <Routes>
          <Route
            path="/"
            element={
              <QuotePage
                editor={editor}
                products={products}
                busy={busy}
                openCatalog={() => navigate("/catalogo")}
              />
            }
          />
          <Route
            path="/catalogo"
            element={
              <CatalogPage
                editor={catalogEditor}
                products={products}
                onChoose={choose}
              />
            }
          />
          <Route
            path="/historial"
            element={<History history={history} onDuplicate={duplicate} />}
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </div>
    </>
  );
}
