import { expect, it } from "vitest";
import { clarify } from "./clarification";
const line = { raw: "2 tubos", qty: 2, sku: "", options: ["PV12", "PV34"] };
const find = (sku: string) => ({
  sku,
  name: sku === "PV12" ? "Tubo ½" : "Tubo ¾",
  cents: 500,
});
it("solo aplica una respuesta a una referencia inequívoca", () => {
  expect(clarify("de media", line, find)).toBe("PV12");
  expect(clarify("tres cuartos", line, find)).toBe("PV34");
  expect(clarify("pv34", line, find)).toBe("PV34");
  expect(clarify("1/4", line, find)).toBe("");
  expect(clarify("1/2", line, () => find("PV12"))).toBe("");
  expect(clarify("4 codos", line, find)).toBeNull();
});
