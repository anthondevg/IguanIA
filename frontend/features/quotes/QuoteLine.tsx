import {
  Minus,
  Plus,
  Package,
  Layers3,
  Cylinder,
  PaintBucket,
  Construction,
  X,
} from "lucide-react";
import type { Line } from "./models";
import type { Product } from "../catalog";

import { money } from "../../shared/money";
type Props = {
  line: Line;
  product?: Product;
  onPick: () => void;
  onRemove: () => void;
  onQuantity: (qty: number) => void;
};
const icons: Record<string, typeof Package> = {
  CE: Layers3,
  PV: Cylinder,
  PB: PaintBucket,
  CA: Construction,
};
export function QuoteLine({
  line,
  product,
  onPick,
  onRemove,
  onQuantity,
}: Props) {
  const Icon = icons[line.sku.slice(0, 2)] ?? Package;
  return (
    <div className="line">
      <button className="product" title="Cambiar producto" onClick={onPick}>
        <i>
          <Icon />
        </i>
        <div>
          {product?.name || line.raw}
          <small>
            {product
              ? product.sku + " · " + money(product.cents)
              : "Elegir producto"}
          </small>
          {line.alias && line.options.includes(line.sku) && (
            <small>Nombre local · {line.alias}</small>
          )}
        </div>
      </button>
      <div className="count">
        <button
          aria-label={"Restar " + line.raw}
          disabled={line.qty <= 1}
          onClick={() => onQuantity(line.qty - 1)}
        >
          <Minus />
        </button>
        {line.qty}
        <button
          aria-label={"Sumar " + line.raw}
          disabled={line.qty >= 9999}
          onClick={() => onQuantity(line.qty + 1)}
        >
          <Plus />
        </button>
      </div>
      <b>{product ? money(product.cents * line.qty) : "—"}</b>
      <button aria-label={"Eliminar " + line.raw} onClick={onRemove}>
        <X />
      </button>
    </div>
  );
}
