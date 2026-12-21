import { chromium } from "playwright";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
const browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL ?? "msedge", headless: true });
try {
  const page = await browser.newPage();
  page.setDefaultTimeout(12000);
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const response = await page.goto(process.argv[2]);
  console.log(response.status(), page.url(), await page.title());
  await page.getByText("7,043", { exact: true }).waitFor();
  const go = async (name) =>
    page.getByRole("button", { name, exact: true }).click();
  await page
    .getByRole("combobox", { name: "Contract", exact: true })
    .selectOption("One year");
  await page.locator(".metrics").getByText("1,473", { exact: true }).waitFor();
  await go("Model evidence");
  await page.getByText("0.844", { exact: true }).first().waitFor();
  await go("Churn drivers");
  await page
    .locator(".explanation-image")
    .first()
    .evaluate((img) => img.decode());
  await go("Score a customer");
  await go("Calculate churn score");
  assert.equal(await page.locator(".prediction-score").textContent(), "65.5%");
  await go("Review queue");
  await page.getByText("768", { exact: true }).first().waitFor();
  const download = page.waitForEvent("download");
  await go("Export displayed CSV");
  const csv = await readFile(await (await download).path(), "utf8");
  assert.equal(csv.trim().split("\n").length, 26);
  assert(csv.includes("DEMO-0001"));
  await go("Simulated experiment");
  await page.locator(".simulation-banner").waitFor();
  await page.setViewportSize({ width: 390, height: 844 });
  await go("Overview");
  assert(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  );
  assert.deepEqual(errors, []);
  console.log(
    "PASS: six pages, filter, SHAP, 65.5% score, 25-row export and mobile width",
  );
} finally {
  await browser.close();
}
