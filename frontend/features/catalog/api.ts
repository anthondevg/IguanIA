import { queryOptions } from "@tanstack/react-query";
import { request } from "../../shared/http";
import { productSchema, type Product } from "./models";

const products = productSchema.array();

export const catalogQuery = queryOptions({
  queryKey: ["catalog"],
  queryFn: () => request("catalog", products),
});

export function previewProducts(file: File) {
  const form = new FormData();
  form.append("file", file);
  return request("preview", products, form);
}

export function saveProducts(rows: Product[]) {
  return request("products", products, rows);
}
