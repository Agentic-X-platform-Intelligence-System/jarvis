import { defineConfig } from '@playwright/test';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';

const data = mkdtempSync(join(tmpdir(), 'axis-studio-e2e-'));
const root = resolve(__dirname, '../..');
const python = process.platform === 'win32' ? '.venv/Scripts/python.exe' : '.venv/bin/python';

export default defineConfig({
  testDir: './e2e',
  workers: 1,
  timeout: 60_000,
  use: {
    baseURL: 'http://127.0.0.1:3000',
    channel: process.env.PLAYWRIGHT_BROWSER_CHANNEL || undefined,
    trace: 'retain-on-failure',
  },
  webServer: [
    {
      command: '"' + python + '" -m uvicorn axis_studio.api:create_app --factory --host 127.0.0.1 --port 8765',
      cwd: root, url: 'http://127.0.0.1:8765/v1/projects', timeout: 60_000,
      env: { AXIS_STUDIO_DATA: data, AXIS_STUDIO_TOKEN: 'e2e-founder' },
      reuseExistingServer: false,
    },
    {
      command: 'npm run dev -- --port 3000',
      url: 'http://127.0.0.1:3000', timeout: 120_000, reuseExistingServer: false,
    },
  ],
});
