import { test, expect } from "@playwright/test";
import { readFile } from "node:fs/promises";

test("overview renders real data and contract filters change the population", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.getByText("7,043", { exact: true })).toBeVisible();
  const baseline = await page.request.get("/api/dashboard");
  const payload = await baseline.json();
  await page
    .getByRole("combobox", { name: "Contract", exact: true })
    .selectOption("One year");
  const count = payload.population.filter(
    (r: { Contract: string }) => r.Contract === "One year",
  ).length;
  await expect(
    page
      .locator(".metrics")
      .getByText(count.toLocaleString("en-US"), { exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Reset filters" }).click();
  await expect(page.getByText("7,043", { exact: true })).toBeVisible();
  await page.screenshot({
    path: "../reports/figures/dashboard_overview.png",
    fullPage: true,
  });
});

test("all evidence views and explanation images load without browser errors", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("/");
  await expect(page.getByText("7,043", { exact: true })).toBeVisible();
  await page
    .getByRole("button", { name: "Model evidence", exact: true })
    .click();
  await expect(
    page.getByRole("heading", { name: "Model and decision policy comparison" }),
  ).toBeVisible();
  await expect(
    page.locator(".metrics").getByText("0.844", { exact: true }),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Churn drivers", exact: true })
    .click();
  await page.getByLabel("Example account").selectOption("1");
  await expect(page.locator(".case-summary")).toContainText("4895-TMWIR");
  await expect(
    page.getByAltText("SHAP contributions for 4895-TMWIR"),
  ).toBeVisible();
  await expect
    .poll(() =>
      page
        .getByAltText("SHAP contributions for 4895-TMWIR")
        .evaluate((img: HTMLImageElement) => img.naturalWidth),
    )
    .toBeGreaterThan(0);
  await page
    .getByRole("button", { name: "Simulated experiment", exact: true })
    .click();
  await expect(
    page.getByText("Outcomes are simulated, not observed treatment results.", {
      exact: false,
    }),
  ).toBeVisible();
  expect(errors).toEqual([]);
});

test("scoring handles missing charges, service dependencies, and stale results", async ({
  page,
}) => {
  await page.goto("/");
  await page
    .getByRole("button", { name: "Score a customer", exact: true })
    .click();
  await page.getByRole("button", { name: "Calculate churn score" }).click();
  await expect(page.locator(".prediction-score")).toHaveText("65.5%");
  await page.getByLabel("Total charges are unknown").check();
  await expect(page.locator(".prediction-score")).toHaveCount(0);
  await page
    .getByRole("combobox", { name: "Internet service", exact: true })
    .selectOption("No");
  await expect(
    page.getByLabel("Online security", { exact: true }),
  ).toBeDisabled();
  await page.getByLabel("Phone service", { exact: true }).uncheck();
  await expect(
    page.getByLabel("Multiple lines", { exact: true }),
  ).toBeDisabled();
  await page.getByLabel("Tenure in months").fill("0");
  await page.getByRole("button", { name: "Calculate churn score" }).click();
  await expect(page.locator(".prediction-score")).toBeVisible();
  await page.getByText("Inspect derived SQL features").click();
  await expect(page.locator(".prediction")).toContainText("Missing");
});

test("queue export contains exactly the displayed, filtered rows and handles no matches", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Review queue", exact: true }).click();
  await page
    .getByRole("combobox", { name: "Contract", exact: true })
    .selectOption("One year");
  const ids = await page.locator("tbody tr td:first-child").allTextContents();
  expect(ids.length).toBeGreaterThan(0);
  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export displayed CSV" }).click();
  const download = await downloadPromise;
  const contents = await readFile((await download.path())!, "utf8");
  const lines = contents.trim().split(/\r?\n/);
  expect(
    lines.slice(1).map((line) => line.split(",")[0].replaceAll('"', "")),
  ).toEqual(ids);
  expect(lines.length).toBe(ids.length + 1);
  await page.getByLabel("Search customer").fill("no-such-account");
  await expect(
    page.getByRole("heading", { name: "No matching customers" }),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Export displayed CSV" }),
  ).toBeDisabled();
});

test("mobile layout, keyboard navigation and local font", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(page.getByText("7,043", { exact: true })).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
  expect(await page.evaluate(() => document.fonts.check("14px Manrope"))).toBe(
    true,
  );
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.keyboard.press("Tab");
  await expect(
    page.getByRole("link", { name: "Skip to content" }),
  ).toBeFocused();
  await page
    .getByRole("button", { name: "Score a customer", exact: true })
    .click();
  await expect(page.getByLabel("Tenure in months")).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.screenshot({
    path: "../reports/figures/dashboard_mobile.png",
    fullPage: true,
  });
});

test("API error shows recovery and retry reloads the workspace", async ({
  page,
}) => {
  await page.route("**/api/dashboard", (route) =>
    route.fulfill({ status: 503, body: "{}", contentType: "application/json" }),
  );
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "Unable to open this workspace" }),
  ).toBeVisible();
  await page.unroute("**/api/dashboard");
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.getByText("7,043", { exact: true })).toBeVisible();
});

test("a score just below the decision threshold stays distinguishable", async ({
  page,
}) => {
  const payload = await (await page.request.get("/api/dashboard")).json();
  const example = payload.explanations.cases.find(
    (item: { customerID: string }) => item.customerID === "4895-TMWIR",
  );
  expect(example.flagged).toBe(false);
  await page.route("**/api/predict", (route) =>
    route.fulfill({
      json: {
        score: example.score,
        flagged: example.flagged,
        threshold: payload.settings.selected_threshold,
        features: {},
      },
    }),
  );
  await page.goto("/");
  await page
    .getByRole("button", { name: "Score a customer", exact: true })
    .click();
  await page.getByRole("button", { name: "Calculate churn score" }).click();
  await expect(page.locator(".prediction-score")).toHaveText("15.9753%");
  await expect(
    page.getByRole("heading", { name: "Below the review threshold" }),
  ).toBeVisible();
});
