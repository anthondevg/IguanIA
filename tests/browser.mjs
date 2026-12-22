import { chromium } from "playwright";
import { spawn } from "node:child_process";
import { createInterface } from "node:readline";
import assert from "node:assert/strict";
const proc = spawn(
  process.env.PYTHON || "python",
  ["-m", "tests.browser_bridge"],
  {
    stdio: ["pipe", "pipe", "inherit"],
  },
);
const queue = [];
createInterface({ input: proc.stdout }).on("line", (l) =>
  queue.shift()(JSON.parse(l)),
);
const browser = await chromium.launch({ channel: "chrome" });
try {
  const p = await browser.newPage({ viewport: { width: 1280, height: 820 } });
  p.setDefaultTimeout(7000);
  const errors = [];
  p.on("pageerror", (error) => errors.push(error.message));
  let delayHistory = false;
  let releaseHistory;
  const historyGate = new Promise((resolve) => {
    releaseHistory = resolve;
  });
  await p.route("**/*", async (route) => {
    const r = route.request();
    if (
      delayHistory &&
      r.method() === "GET" &&
      new URL(r.url()).pathname === "/api/quotes"
    ) {
      await historyGate;
    }
    const [status, contentType, body] = await new Promise((resolve) => {
      queue.push(resolve);
      proc.stdin.write(
        JSON.stringify([
          new URL(r.url()).pathname,
          r.method(),
          r.headers(),
          r.postDataBuffer()?.toString("base64") || "",
        ]) + "\n",
      );
    });
    await route.fulfill({
      status,
      contentType,
      body: Buffer.from(body, "base64"),
    });
  });
  await p.goto("http://localhost/");
  const click = (t) => p.getByText(t, { exact: false }).first().click();
  await click("Probar con un ejemplo");
  await p.locator(".option").first().waitFor();
  assert.match(await p.locator("strong").innerText(), /87,00/);
  await p.locator(".option").first().click();
  assert.match(await p.locator("strong").innerText(), /99,00/);
  // El POST devuelve el ID antes de que llegue la nueva lista de cotizaciones.
  delayHistory = true;
  await click("Aprobar y generar");
  await p.getByText("Abrir PDF").waitFor();
  await p.waitForFunction(
    () => JSON.parse(localStorage.getItem("iggy-draft")).approved === 1,
  );
  releaseHistory();
  await p.locator('[aria-busy="false"]').waitFor();
  await p.reload();
  await p.getByText("Abrir PDF").waitFor();
  await p.setViewportSize({ width: 375, height: 812 });
  assert(await p.evaluate(() => document.documentElement.scrollWidth <= 375));
  await p.locator(".count button").nth(1).click();
  assert.match(await p.locator("strong").innerText(), /108,00/);
  await click("Historial");
  await p.getByText("Abrir PDF").waitFor();
  assert.match(await p.locator("main").innerText(), /99,00/);
  await click("Catálogo");
  await p.waitForURL("**/#/catalogo");
  await p.reload();
  await p.getByRole("heading", { name: "Catálogo" }).waitFor();
  await p.goBack();
  await p.getByRole("heading", { name: "Historial" }).waitFor();
  await p.goForward();
  await p.getByRole("heading", { name: "Catálogo" }).waitFor();
  await p.locator("input[type=file]").setInputFiles({
    name: "test.csv",
    mimeType: "text/csv",
    buffer: Buffer.from(
      "SKU,Nombre,Precio\nAB12,Martillo,7.50\nCE42,Cemento,10.00",
    ),
  });
  await p.getByText("Confirmar importación").waitFor();
  await click("Historial");
  await p.getByText("Abrir PDF").waitFor();
  await click("Catálogo");
  await click("Confirmar importación");
  await p.locator(".entry").filter({ hasText: "Martillo" }).waitFor();
  // Cinco sacos suben de 9 a 10 USD. El original debe seguir en 99 USD.
  await click("Historial");
  p.once("dialog", (dialog) => dialog.accept());
  await click("Duplicar a precios actuales");
  assert.match(await p.locator("strong").innerText(), /104,00/);
  await p.reload();
  await p.getByText("$104,00", { exact: true }).waitFor();
  await click("Historial");
  await p.getByText("Abrir PDF").waitFor();
  assert.match(await p.locator(".entry").innerText(), /99,00/);
  assert.deepEqual(errors, []);
  console.log(
    "PASS: Chrome, mobile width, parse, ambiguity, approve, edit, history, import, duplicate, reload, delayed history, back/forward",
  );
} finally {
  proc.stdin.end();
  await browser.close();
}
