import { MessageSquareText, Package, Files, Store } from "lucide-react";
import { NavLink } from "react-router";
import { Iggy } from "../shared/Iggy";

const links = [
  { path: "/", label: "Cotización", icon: MessageSquareText },
  { path: "/catalogo", label: "Catálogo", icon: Package },
  { path: "/historial", label: "Historial", icon: Files },
];

export function Navigation() {
  return (
    <header>
      <div className="brand">
        <Iggy />
        Iguan<span>IA</span>
      </div>
      <nav aria-label="Principal">
        {links.map(({ path, label, icon: Icon }) => (
          <NavLink key={path} to={path} end>
            <Icon />
            {label}
          </NavLink>
        ))}
      </nav>
      <div className="shop">
        <Store /> Ferretería El Llano
      </div>
    </header>
  );
}
