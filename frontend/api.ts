import type { Line, Product, SavedQuote } from "./models";
async function request<T>(path: string, body?: unknown): Promise<T> {
  const response = await fetch(
    "/api/" + path,
    body === undefined
      ? {}
      : {
          method: "POST",
          headers:
            body instanceof FormData
              ? {}
              : { "Content-Type": "application/json" },
          body: body instanceof FormData ? body : JSON.stringify(body),
        },
  );
  const result = await response.json();
  if (!response.ok)
    throw Error(
      typeof result.detail === "string"
        ? result.detail
        : "Verifica los campos e intenta de nuevo.",
    );
  return result;
}

type Approval = {
  customer: string;
  items: { sku: string; qty: number; cents: number }[];
};
export const api = {
  catalog: () => request<Product[]>("catalog"),
  history: () => request<SavedQuote[]>("quotes"),
  parse: (text: string) => request<Line[]>("parse", { text }),
  approve: (quote: Approval) => request<number>("quotes", quote),
  saveProducts: (rows: Product[]) => request<Product[]>("products", rows),
  preview(file: File) {
    const form = new FormData();
    form.append("file", file);
    return request<Product[]>("preview", form);
  },
};
