import { describe, expect, it } from "vitest";
import { buildApproval, emptyDraft, summarize } from "./draft";
import { draftSchema, savedQuoteSchema } from "./models";

const product = { sku: "PV12", name: "Tubo", cents: 600 };
const line = { raw: "2 tubos", sku: "PV12", qty: 2, options: ["PV12"] };
const draft = { ...emptyDraft, lines: [line] };

describe("Cotizaciones", () => {
  it("excluye las referencias pendientes del subtotal", () => {
    const pending = { ...line, sku: "" };
    const summary = summarize({ ...draft, lines: [line, pending] }, [product]);
    expect(summary.total).toBe(1200);
    expect(summary.pendingIndex).toBe(1);
    expect(summary.question).toEqual(pending);
  });
  it("impide enviar líneas que ya no están en el catálogo", () => {
    expect(() => buildApproval(draft, () => undefined)).toThrow("referencia");
  });
  it("mantiene líneas repetidas y envía el precio unitario en centavos", () => {
    const order = buildApproval(
      { ...draft, lines: [line, line] },
      () => product,
    );
    const item = { sku: "PV12", qty: 2, cents: 600 };
    expect(order.items).toEqual([item, item]);
  });
  it("rechaza cantidades corruptas al recuperar un borrador", () => {
    expect(draftSchema.safeParse(draft).success).toBe(true);
    expect(
      draftSchema.safeParse({ ...draft, lines: [{ ...line, qty: -1 }] })
        .success,
    ).toBe(false);
  });
  it("valida los precios de cada línea del historial", () => {
    const saved = {
      id: 1,
      customer: "Ana",
      created: "2026-12-20",
      total: 1200,
      items: [{ ...product, qty: 2, cents: "600" }],
    };
    expect(savedQuoteSchema.safeParse(saved).success).toBe(false);
  });
});
