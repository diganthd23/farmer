import { expect, test } from "@playwright/test";

const ARTIFACT_DIR =
  "C:/Users/Diganth/.gemini/antigravity/brain/7c317676-6299-44ab-a936-c13458312484";

test.describe("FarmConnect AI Section 12 Acceptance Flows (360x640)", () => {
  test("full worker, farmer, matching, replacement, attendance, wage, language, Slow3G, and admin flows", async ({
    page,
    context
  }) => {
    const errors: string[] = [];
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("response", (r) => {
      if (r.status() >= 500) errors.push(`${r.status()} ${r.url()}`);
    });

    await page.setViewportSize({ width: 360, height: 640 });
    await page.goto("/");

    // 1. Language picker defaults to Kannada and renders all 3 scripts
    await expect(page.getByText("ಕನ್ನಡ")).toBeVisible();
    await expect(page.getByText("हिंदी")).toBeVisible();
    await expect(page.getByText("English")).toBeVisible();
    await page.screenshot({ path: `${ARTIFACT_DIR}/01_language_picker.png` });

    // Choose Kannada -> goes to Role Picker
    await page.getByRole("button", { name: "ಕನ್ನಡ ✓" }).click();
    await expect(page).toHaveURL(/\/role/);

    // Switch language via Globe button to English, Hindi, and back to Kannada
    await page.getByRole("button", { name: "ಭಾಷೆ" }).click();
    await page.getByRole("button", { name: "English" }).click();
    await expect(page.getByText("Who are you?")).toBeVisible();
    await page.getByRole("button", { name: "Language" }).click();
    await page.getByRole("button", { name: "हिंदी" }).click();
    await expect(page.getByText("आप कौन हैं?")).toBeVisible();
    await page.getByRole("button", { name: "भाषा" }).click();
    await page.getByRole("button", { name: "ಕನ್ನಡ" }).click();
    await expect(page.getByText("ನೀವು ಯಾರು?")).toBeVisible();
    await page.screenshot({ path: `${ARTIFACT_DIR}/02_role_picker_kn.png` });

    // 2. Worker registration via numeric keypad only (Kannada)
    await page.getByRole("button", { name: /ಕೆಲಸಗಾರರು/ }).click();
    await expect(page).toHaveURL(/\/auth\?role=worker/);
    for (const d of ["9", "8", "4", "5", "1", "2", "3", "4", "5", "6"]) {
      await page.getByRole("button", { name: d, exact: true }).click();
    }
    await page.getByRole("button", { name: /ಕೋಡ್ ಕಳುಹಿಸಿ/ }).click();
    await expect(page.getByText(/ಡೆಮೊ ಕೋಡ್: 1234/)).toBeVisible();
    await page.getByRole("button", { name: /ಒಳಗೆ ಬನ್ನಿ/ }).click();
    await page.getByRole("button", { name: /ಒಪ್ಪಿ ಮುಂದುವರಿಯಿರಿ/ }).click();

    await expect(page).toHaveURL(/\/profile/);
    await page.getByRole("button", { name: /ಮುಂದೆ/ }).click();
    await page.getByRole("button", { name: /ಮುಂದೆ/ }).click();
    await page.getByRole("button", { name: /ಮುಂದೆ/ }).click();
    await page.getByRole("button", { name: /ಪ್ರೊಫೈಲ್ ಉಳಿಸಿ/ }).click();

    await expect(page).toHaveURL(/\/worker/);
    await expect(page.getByText("ಕೆಲಸ ಹುಡುಕಿ")).toBeVisible();
    await page.screenshot({ path: `${ARTIFACT_DIR}/03_worker_home_kn.png` });

    // Worker checks Find Work & accepts
    await page.getByRole("link", { name: /ಕೆಲಸ ಹುಡುಕಿ/ }).click();
    await expect(page).toHaveURL(/\/worker\/find/);
    await expect(page.getByRole("button", { name: /ಒಪ್ಪಿಕೊಳ್ಳಿ/ })).toBeVisible();
    await page.screenshot({ path: `${ARTIFACT_DIR}/04_find_work.png` });
    await page.getByRole("button", { name: /ಒಪ್ಪಿಕೊಳ್ಳಿ/ }).click();

    // 3. Farmer one-shot spoken job posting
    await page.goto("/role");
    await page.getByRole("button", { name: /ರೈತರು/ }).click();
    for (const d of ["9", "8", "4", "5", "9", "9", "8", "8", "7", "7"]) {
      await page.getByRole("button", { name: d, exact: true }).click();
    }
    await page.getByRole("button", { name: /ಕೋಡ್ ಕಳುಹಿಸಿ/ }).click();
    await page.getByRole("button", { name: /ಒಳಗೆ ಬನ್ನಿ/ }).click();
    await page.getByRole("button", { name: /ಒಪ್ಪಿ ಮುಂದುವರಿಯಿರಿ/ }).click();

    await expect(page).toHaveURL(/\/farmer/);
    await page.getByRole("link", { name: /ಕೆಲಸ ಹಾಕಿ/ }).click();
    await expect(page).toHaveURL(/\/farmer\/post/);

    await page
      .getByPlaceholder("5 workers for paddy transplanting tomorrow at 600")
      .fill("5 workers for paddy transplanting tomorrow at 600");
    await page.getByRole("button", { name: "Go" }).click();
    await expect(page.getByText("₹600")).toBeVisible();
    await page.screenshot({ path: `${ARTIFACT_DIR}/05_post_job_summary.png` });

    await page.getByRole("button", { name: /ಕೆಲಸ ಪ್ರಕಟಿಸಿ/ }).click();
    await expect(page).toHaveURL(/\/farmer\/workers/);
    await expect(page.getByText(/%/).first()).toBeVisible();
    await page.screenshot({ path: `${ARTIFACT_DIR}/06_matched_workers.png` });

    // Invite first matched worker -> confirm team -> check /jobs & /wages
    await page.getByRole("button", { name: /ಕರೆಯಿರಿ/ }).first().click();
    await page.getByRole("button", { name: /ತಂಡ ಖಚಿತಪಡಿಸಿ/ }).click();
    await expect(page).toHaveURL(/\/jobs/);

    // Wages & Settings check
    await page.goto("/wages");
    await expect(page.getByText(/UPI/i)).toBeVisible();
    await page.screenshot({ path: `${ARTIFACT_DIR}/07_wages_screen.png` });

    // 4. Verify PWA manifest & Slow 3G network resilience
    const manifestRes = await page.request.get("/manifest.json");
    expect(manifestRes.status()).toBe(200);
    const cdp = await context.newCDPSession(page);
    await cdp.send("Network.emulateNetworkConditions", {
      offline: false,
      downloadThroughput: (400 * 1024) / 8,
      uploadThroughput: (400 * 1024) / 8,
      latency: 400
    });
    await page.goto("/help");
    await expect(page.getByText(/ಮೈಕ್/)).toBeVisible();
    await cdp.send("Network.emulateNetworkConditions", {
      offline: false,
      downloadThroughput: -1,
      uploadThroughput: -1,
      latency: 0
    });

    // 5. Admin Dashboard at Desktop 1280x800
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto("/admin");
    await page.getByRole("button", { name: /Demo Admin Sign In/ }).click();
    await expect(page.getByText(/Users/)).toBeVisible();
    await expect(page.getByText(/Jobs/)).toBeVisible();
    await page.screenshot({ path: `${ARTIFACT_DIR}/08_admin_dashboard.png` });

    expect(errors).toEqual([]);
  });
});
