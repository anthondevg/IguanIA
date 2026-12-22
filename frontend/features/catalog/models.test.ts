import { expect, it } from "vitest";
import { filterProducts } from "./models";

it("encuentra productos por nombre o SKU sin distinguir mayúsculas", () => {
  const catalog = [{ sku: "PV12", name: "Tubo PVC", cents: 600 }];
  expect(filterProducts(catalog, " pv12 ")).toEqual(catalog);
  expect(filterProducts(catalog, "tubo")).toEqual(catalog);
  expect(filterProducts(catalog, "codo")).toEqual([]);
});
