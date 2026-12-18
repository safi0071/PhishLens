/**
 * Runs before `npm test` (npm's `pretest` hook).
 *
 * The unit tests run in headless Chrome through Vitest's WebdriverIO provider.
 * On a machine with no cached browser (every fresh CI runner), WebdriverIO first
 * downloads Chrome for Testing and a matching chromedriver; that download does
 * not fit inside Vitest's 60-second browser-connect timeout, so the test run
 * fails before a single test executes. Starting and closing one session here
 * performs the download outside that timeout. When the browser is already
 * cached this takes a second or two.
 */
import { remote } from 'webdriverio';

const started = Date.now();
const browser = await remote({
  logLevel: 'error',
  capabilities: {
    browserName: 'chrome',
    'goog:chromeOptions': { args: ['--headless=new'] },
  },
});
const version = browser.capabilities.browserVersion;
await browser.deleteSession();
console.log(`test browser ready: chrome ${version} (${Date.now() - started} ms)`);
