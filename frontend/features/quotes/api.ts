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

const esquemaSugerencia = z
  .object({
    source: z.string(),
    product: z.string(),
    quantity: z.int().min(1).max(9999).nullable(),
    unit: z.string().nullable(),
    diameter: z.string().nullable(),
    usage: z.string().nullable(),
    options: z.array(z.string()),
    alias: z.string().nullable(),
  })
  .transform((dato) => ({
    fragmento: dato.source,
    producto: dato.product,
    cantidad: dato.quantity,
    unidad: dato.unit,
    diametro: dato.diameter,
    uso: dato.usage,
    opciones: dato.options,
    alias: dato.alias,
  }));
export type SugerenciaCatalogo = z.infer<typeof esquemaSugerencia>;
export function interpretOrder(text: string) {
  return request("ai/interpret", esquemaSugerencia.array().min(1), { text });
}

const respuestaAgente = z.object({
  materiales: esquemaSugerencia.array().min(1),
  busquedas: z.array(
    z.object({
      consulta: z.string(),
      referencias: z.array(z.string()),
      modo: z.string().default("local"),
      lexicos: z.array(z.string()).default([]),
      semanticos: z.array(z.string()).default([]),
    }),
  ),
  turnos: z.int().positive(),
});
export async function analizarPedido({
  texto,
  conCatalogo,
}: {
  texto: string;
  conCatalogo: boolean;
}) {
  if (conCatalogo)
    return request("ai/consultar", respuestaAgente, { text: texto });
  return { materiales: await interpretOrder(texto), busquedas: [], turnos: 1 };
}
