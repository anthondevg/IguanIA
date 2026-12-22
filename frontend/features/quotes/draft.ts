import type { Product } from "../catalog";
import type { Draft, Approval } from "./models";
export const emptyDraft: Draft = {
  customer: "",
  lines: [],
  messages: [],
  approved: 0,
  review: false,
};
export function summarize(draft: Draft, products: Product[]) {
  const bySku = new Map(products.map((product) => [product.sku, product]));
  const findProduct = (sku: string) => bySku.get(sku);
  const pendingIndex = draft.lines.findIndex((line) => !bySku.has(line.sku));
  const total = draft.lines.reduce(
    (sum, line) => sum + (findProduct(line.sku)?.cents ?? 0) * line.qty,
    0,
  );
  return {
    findProduct,
    pendingIndex,
    total,
    question: draft.lines[pendingIndex],
  };
}

export function buildApproval(
  draft: Draft,
  findProduct: (sku: string) => Product | undefined,
): Approval {
  const items = draft.lines.map(({ sku, qty }) => {
    const product = findProduct(sku);
    if (!product) throw new Error("Elige una referencia para cada producto.");
    return { sku, qty, cents: product.cents };
  });
  return { customer: draft.customer, items };
}
