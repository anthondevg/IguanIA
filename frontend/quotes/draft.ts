import type { Draft, Product } from "../models";
export const emptyDraft: Draft = {
  customer: "",
  lines: [],
  messages: [],
  approved: 0,
  review: false,
};
const storageKey = "iggy-draft";

export function loadDraft(): Draft {
  try {
    const draft = JSON.parse(localStorage.getItem(storageKey) ?? "null");
    if (Array.isArray(draft?.lines) && Array.isArray(draft.messages))
      return draft;
  } catch {
    // Un borrador ilegible no debe impedir que se abra la aplicación.
  }
  return emptyDraft;
}

export function saveDraft(draft: Draft) {
  localStorage.setItem(storageKey, JSON.stringify(draft));
}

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
