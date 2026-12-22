import { chromium } from "playwright";
import { spawn } from "node:child_process";
import { createInterface } from "node:readline";
import assert from "node:assert/strict";
const proc = spawn(process.env.PYTHON || "python", ["-m", "tests.browser_bridge"], {
  stdio: ["pipe", "pipe", "inherit"],
});
const queue = [];
createInterface({ input: proc.stdout }).on("line", (l) =>
  queue.shift()(JSON.parse(l)),
);
const browser = await chromium.launch({ channel: "chrome" });
try {
  const p = await browser.newPage({ viewport: { width: 1280, height: 820 } });
  p.setDefaultTimeout(7000);
  p.on("pageerror", console.error);
  await p.route("**/*", async (route) => {
    const r = route.request();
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
  await click("Aprobar y generar");
  await p.locator("a").waitFor();
  await p.setViewportSize({ width: 375, height: 812 });
  assert(await p.evaluate(() => document.documentElement.scrollWidth <= 375));
  await p.locator(".count button").nth(1).click();
  assert.match(await p.locator("strong").innerText(), /108,00/);
  await click("Historial");
  await p.locator("a").waitFor();
  assert.match(await p.locator("main").innerText(), /99,00/);
  await click("Catálogo");
  await p.locator("input[type=file]").setInputFiles({
    name: "test.csv",
    mimeType: "text/csv",
    buffer: Buffer.from(
      "SKU,Nombre,Precio\nAB12,Martillo,7.50\nCE42,Cemento,10.00",
    ),
  });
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
  assert.match(await p.locator(".entry").innerText(), /99,00/);
  console.log(
    "PASS: Chrome, mobile width, parse, ambiguity, approve, edit, history, import, duplicate, reload",
  );
} finally {
  proc.stdin.end();
  await browser.close();
}
