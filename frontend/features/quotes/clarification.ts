import type { Line } from "./models";
import type { Product } from "../catalog";

// Una respuesta corta solo puede seleccionar una de las opciones de la línea pendiente.
export function clarify(
  value: string,
  line: Line | undefined,
  findProduct: (sku: string) => Product | undefined,
) {
  if (!line?.options.length) return null;
  const reply = value
    .trim()
    .toLowerCase()
    .replace(/[.!]+$/, "");
  const exact = line.options.find((sku) => sku.toLowerCase() === reply);
  if (exact) return exact;
  const size = reply
    .replace(/^(?:la |el )?(?:de )?/, "")
    .replace(/(?: pulgadas?|["″])$/, "")
    .replace(/\s*\/\s*/g, "/")
    .replace(/^(?:media|½)$/, "1/2")
    .replace(/^(?:tres cuartos|¾)$/, "3/4");
  if (!/^\d+\/\d+$/.test(size)) return null;
  const matches = line.options.filter((sku) => {
    const name = findProduct(sku)?.name ?? "";
    const normalized = name
      .replace(/(\d)(?=[½¾])/g, "$1 ")
      .replaceAll("½", "1/2")
      .replaceAll("¾", "3/4")
      .replace(/\s*\/\s*/g, "/");
    return normalized.match(/(?:\d+ )?\d+\/\d+/g)?.includes(size);
  });
  return matches.length === 1 ? matches[0] : "";
}
