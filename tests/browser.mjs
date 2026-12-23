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
  const ejemplos = p.getByLabel("Cargar pedido de prueba");
  await ejemplos.selectOption({ label: "Herramientas · material" });
  const mensaje = p.getByLabel("Lista de productos");
  assert.match(await mensaje.inputValue(), /brocas para concreto/);
  await mensaje.fill("");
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
  p.once("dialog", (dialog) => dialog.accept());
  await p.getByRole("button", { name: "Nueva", exact: true }).click();
  async function send(message) {
    await p.getByLabel("Lista de productos").fill(message);
    await p.getByLabel("Agregar lista").click();
  }
  await send("2 tubos de PVC y 3 pega fuerte");
  await p.getByText("¿Cuál necesitas?").waitFor();
  await send("de media");
  await p.getByText("¿Qué referencia corresponde?").waitFor();
  assert.equal(await p.locator(".count").count(), 2);
  await click("Revisar manualmente");
  await click("Adhesivo PVC");
  await click("Proponer nombre local");
  assert.equal(await p.getByLabel("Nombre local").inputValue(), "pega fuerte");
  await click("Enviar a revisión");
  await p.getByText("Propuesta guardada.", { exact: false }).waitFor();
  await click("Catálogo");
  await click("Vocabulario local");
  await click("Aprobar término");
  await p.getByText("Aprobado", { exact: true }).waitFor();
  assert(await p.evaluate(() => document.documentElement.scrollWidth <= 375));
  p.once("dialog", (dialog) => dialog.accept());
  await p.getByRole("button", { name: "Nueva", exact: true }).click();
  await send("4 pega fuerte");
  await p.getByText("Nombre local · pega fuerte").waitFor();
  assert.match(await p.locator("strong").innerText(), /18,00/);
  console.log("PASS: typed clarification and vocabulary review");
  p.once("dialog", (dialog) => dialog.accept());
  await p.getByRole("button", { name: "Nueva", exact: true }).click();
  const message = p.getByLabel("Lista de productos");
  await message.fill("simular fallo");
  await click("Interpretar con IA");
  await p.getByRole("alert").waitFor();
  assert.equal(await message.inputValue(), "simular fallo");
  await message.fill("unos tubos de media");
  await click("Interpretar con IA");
  const add = p.getByRole("button", { name: "Añadir al borrador" });
  await add.waitFor();
  assert(await add.isDisabled());
  await p.getByRole("spinbutton").fill("3");
  await p.getByRole("combobox").selectOption("PV12");
  assert(await p.evaluate(() => document.documentElement.scrollWidth <= 375));
  await add.click();
  await p.locator("strong").filter({ hasText: "$18,00" }).waitFor();
  assert.equal(await p.locator(".count").count(), 1);
  console.log("PASS: AI preview, missing quantity, recovery, draft");
  await message.fill("dos tubos PVC");
  await click("Consultar catálogo con IA");
  await p.getByText("Consultas de Iggy · 2 llamadas al modelo").waitFor();
  await p
    .locator(".consultas-iggy")
    .filter({ hasText: "PV12, PV34" })
    .waitFor();
  assert.equal(await p.getByRole("spinbutton").inputValue(), "2");
  assert.equal(await p.getByRole("combobox").inputValue(), "");
  assert(await p.evaluate(() => document.documentElement.scrollWidth <= 375));
  await p.getByRole("combobox").selectOption("PV34");
  await add.click();
  await p.locator("strong").filter({ hasText: "$34,00" }).waitFor();
  console.log("PASS: consultas del agente, ambigüedad y precio local");
  assert.deepEqual(errors, []);
  console.log(
    "PASS: Chrome, mobile width, parse, ambiguity, approve, edit, history, import, duplicate, reload, delayed history, back/forward",
  );
} finally {
  proc.stdin.end();
  await browser.close();
}
