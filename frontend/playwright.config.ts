import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  timeout: 60000,
  use: {
    baseURL: "http://localhost:3000",
    channel: process.env.CI ? undefined : "chrome",
  },
  webServer: [
    {
      command: "python -m uvicorn app.main:app --port 8000",
      cwd: "../backend",
      env: { DATABASE_URL: "sqlite+aiosqlite:///:memory:" },
      url: "http://127.0.0.1:8000/health",
      timeout: 120000,
    },
    { command: "npm run start", url: "http://localhost:3000", timeout: 120000 },
  ],
});
