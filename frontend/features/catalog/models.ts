import { z } from "zod";

export const productSchema = z.object({
  sku: z.string().min(1),
  name: z.string(),
  cents: z.int().positive(),
});
export type Product = z.infer<typeof productSchema>;

export function filterProducts(products: Product[], query: string) {
  const search = query.trim().toLowerCase();
  return products.filter(({ name, sku }) =>
    (name + " " + sku).toLowerCase().includes(search),
  );
}
