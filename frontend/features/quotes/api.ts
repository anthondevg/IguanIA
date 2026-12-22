import { queryOptions } from "@tanstack/react-query";
import { z } from "zod";
import { request } from "../../shared/http";
import { lineSchema, savedQuoteSchema, type Approval } from "./models";

export const historyQuery = queryOptions({
  queryKey: ["quotes"],
  queryFn: () => request("quotes", savedQuoteSchema.array()),
});

export function parseRequest(text: string) {
  return request("parse", lineSchema.array(), { text });
}

export function approveQuote(quote: Approval) {
  return request("quotes", z.int().positive(), quote);
}

const suggestionSchema = z.object({
  source: z.string(),
  product: z.string(),
  quantity: z.int().min(1).max(9999).nullable(),
  unit: z.string().nullable(),
  diameter: z.string().nullable(),
  usage: z.string().nullable(),
  options: z.array(z.string()),
  alias: z.string().nullable(),
});
export type Suggestion = z.infer<typeof suggestionSchema>;
export function interpretOrder(text: string) {
  return request("ai/interpret", suggestionSchema.array().min(1), { text });
}
