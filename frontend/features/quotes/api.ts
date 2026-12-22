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
