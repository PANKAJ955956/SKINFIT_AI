import {execFileSync} from "node:child_process";
import {existsSync} from "node:fs";
import { test, expect } from "@playwright/test";
test("mobile label and layout", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await page.goto("/ingredients");
  await page.getByLabel(/Ingredients,/).fill("Ceramide NP, parfum");
  await page.getByLabel("Declared allergies").fill("fragrance");
  await page.getByText("Check label").click();
  await expect(page.locator("main").getByRole("alert")).toContainText("fragrance");
});
test("account, consent, invalid scan, routine, journal, chat, deletion", async ({
  page,
}) => {
  await page.goto("/register");
  await page.locator("input[type=text]").fill("Example");
  await page
    .locator("input[type=email]")
    .fill("demo" + Date.now() + "@example.org");
  await page.locator("input[type=password]").fill("example test only 42");
  await page.getByLabel(/I understand/).check();
  await page.getByRole("button", { name: "Create Account" }).click();
  await page.waitForURL("**/onboarding");
  await page.getByLabel("Skin type").selectOption("dry");
  await page.getByText("Save profile").click();
  await expect(page.getByText(/Saved ·/)).toBeVisible();
  await page.goto("/privacy");
  await page.getByLabel(/Process photos/).click();
  await expect(page.getByLabel(/Process photos/)).toBeChecked();
  await expect(page.getByLabel(/Process photos/)).toBeEnabled();
  await page.goto("/skin-analysis");
  await page
    .locator("input[type=file]")
    .setInputFiles({
      name: "invalid.jpg",
      mimeType: "image/jpeg",
      buffer: Buffer.from("bad image"),
    });
  await page.getByText("Send for analysis").click();
  await expect(page.locator("main").getByRole("alert")).toContainText("valid still");
  if (existsSync("../models/face.task")) {
    const image=execFileSync("python",["-c","from matplotlib.cbook import get_sample_data; print(get_sample_data('grace_hopper.jpg',asfileobj=False))"],{encoding:"utf8"}).trim();
    await page.reload();
    await page.locator("input[type=file]").setInputFiles(image)
    await page.getByText("Send for analysis").click()
    await expect(page.getByText(/local contrast regions/)).toBeVisible({timeout:30000})
    await expect(page.getByAltText(/Landmarks/)).toBeVisible()
    await page.goto("/dashboard")
    await expect(page.getByText(/local contrast regions/)).toBeVisible()
  }
  await page.goto("/recommendations");
  await page.getByText("Match demo products").click();
  await expect(page.getByText(/Barrier Defense/).first()).toBeVisible();
  await page.goto("/progress");
  await page.getByPlaceholder(/skin feels/).fill("Example journal");
  await page.getByText("Save Today's Entry").click();
  await expect(page.getByText(/Example journal/).first()).toBeVisible();
  await page.goto("/assistant");
  await page.getByText("Morning routine").click();
  await page.getByText("Send", { exact: true }).click();
  await expect(page.getByText(/Source 1/)).toBeVisible();
  await page.goto("/privacy");
  page.on("dialog", (d) => d.accept());
  await page.getByText("Delete account").click();
  await page.waitForURL("http://localhost:3000/");
});
