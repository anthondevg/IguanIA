import { z } from "zod";
import { productSchema } from "../catalog";

export const lineSchema = z.object({
  raw: z.string(),
  alias: z.string().nullish(),
  qty: z.int().min(1).max(9999),
  options: z.array(z.string()),
  sku: z.string(),
});

export const savedQuoteSchema = z.object({
  id: z.int().positive(),
  customer: z.string(),
  created: z.string(),
  total: z.int().nonnegative(),
  items: z.array(productSchema.extend({ qty: z.int().positive() })),
});

export const draftSchema = z.object({
  customer: z.string(),
  lines: z.array(lineSchema),
  messages: z.array(z.string()),
  approved: z.int().nonnegative(),
  review: z.boolean(),
});

export type Line = z.infer<typeof lineSchema>;
export type SavedQuote = z.infer<typeof savedQuoteSchema>;
export type Draft = z.infer<typeof draftSchema>;
export type Approval = {
  customer: string;
  items: { sku: string; qty: number; cents: number }[];
};
