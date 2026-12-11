import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const chrome = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const url = process.env.CATALOG_CHECK_URL || "http://localhost:5174/catalog";
const label = process.env.CATALOG_CHECK_LABEL || "catalog";
const port = 9234;
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "karfansa-catalog-browser-"));
const output = path.resolve("..", "artifacts");
fs.mkdirSync(output, { recursive: true });
const child = spawn(chrome, [
  "--headless=new", "--disable-gpu", "--no-sandbox", "--disable-gpu-sandbox",
  "--disable-software-rasterizer", "--no-first-run", "--no-default-browser-check",
  "--remote-debugging-port=" + port, "--remote-allow-origins=*",
  "--user-data-dir=" + profile,
  "--window-size=1440,900", url,
], { windowsHide: true, stdio: "ignore" });

let ws;
let nextId = 1;
const pending = new Map();
function send(method, params = {}) {
  const id = nextId++;
  return new Promise((resolve, reject) => {
    pending.set(id, { resolve, reject });
    ws.send(JSON.stringify({ id, method, params }));
  });
}
async function evaluate(expression) {
  const result = await send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
  if (result.exceptionDetails) throw new Error(result.exceptionDetails.text);
  return result.result.value;
}
async function wait(ms) { return new Promise((resolve) => setTimeout(resolve, ms)); }
async function screenshot(name, full = false) {
  const result = await send("Page.captureScreenshot", {
    format: "png", captureBeyondViewport: full, fromSurface: true,
  });
  fs.writeFileSync(path.join(output, name), Buffer.from(result.data, "base64"));
}
const widths = [280, 320, 360, 375, 390, 414, 430, 480, 540, 600, 768, 820,
  1024, 1280, 1366, 1440, 1536, 1920, 2560, 3840];
const results = [];
try {
  let target;
  for (let i = 0; i < 40; i++) {
    try {
      const pages = await (await fetch("http://localhost:" + port + "/json")).json();
      target = pages.find((page) => page.type === "page" && page.url.includes("/catalog"));
      if (target) break;
    } catch { /* Chrome is starting. */ }
    await wait(250);
  }
  if (!target) throw new Error("Chrome DevTools target was not available");
  ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    ws.addEventListener("open", resolve, { once: true });
    ws.addEventListener("error", reject, { once: true });
  });
  ws.addEventListener("message", (event) => {
    const message = JSON.parse(event.data);
    if (!message.id || !pending.has(message.id)) return;
    const item = pending.get(message.id);
    pending.delete(message.id);
    if (message.error) item.reject(new Error(message.error.message));
    else item.resolve(message.result);
  });
  await send("Page.enable");
  await send("Runtime.enable");
  let ready = false;
  for (let i = 0; i < 40; i++) {
    ready = await evaluate("!!document.querySelector('.catalog-intro')");
    if (ready) break;
    await wait(250);
  }
  if (!ready) throw new Error("Published catalog did not render");
  for (const width of widths) {
    const height = width <= 600 ? 844 : 900;
    await send("Emulation.setDeviceMetricsOverride", {
      width, height, deviceScaleFactor: 1, mobile: width <= 600, screenWidth: width, screenHeight: height,
    });
    await wait(200);
    const metrics = await evaluate([
      "(() => {",
      "const w = window.innerWidth;",
      "const elements = [...document.querySelectorAll('.catalog *')];",
      "const offenders = elements.filter((el) => {",
      "const style = getComputedStyle(el);",
      "if (style.position === 'fixed' || style.display === 'none' || style.visibility === 'hidden') return false;",
      "const r = el.getBoundingClientRect();",
      "return r.width > 0 && (r.left < -1 || r.right > w + 1);",
      "}).slice(0, 8).map((el) => ({ tag: el.tagName.toLowerCase(),",
      "className: typeof el.className === 'string' ? el.className : '',",
      "left: Math.round(el.getBoundingClientRect().left), right: Math.round(el.getBoundingClientRect().right) }));",
      "return { viewport: w, scrollWidth: document.documentElement.scrollWidth,",
      "pageWidth: document.querySelector('.catalog-page')?.getBoundingClientRect().width,",
      "introWidth: document.querySelector('.catalog-intro')?.getBoundingClientRect().width, offenders };",
      "})()",
    ].join("\n"));
    results.push({ width, ...metrics });
    if ([390, 820, 1440].includes(width)) {
      await screenshot(label + "-" + width + ".png");
      await evaluate("(async()=>{for(let y=0;y<document.documentElement.scrollHeight;y+=650){window.scrollTo(0,y);await new Promise(r=>setTimeout(r,60))}window.scrollTo(0,0);await new Promise(r=>setTimeout(r,120))})()");
      await screenshot(label + "-" + width + "-full.png", true);
    }
  }
  await send("Emulation.setDeviceMetricsOverride", { width: 844, height: 390,
    deviceScaleFactor: 1, mobile: true, screenWidth: 844, screenHeight: 390 });
  const landscape = await evaluate("({viewport: innerWidth, scrollWidth: document.documentElement.scrollWidth})");
  await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844,
    deviceScaleFactor: 1, mobile: true, screenWidth: 390, screenHeight: 844 });
  await evaluate("document.querySelector('.catalog-theme')?.click()");
  await wait(250);
  await screenshot(label + "-390-dark.png");
  await send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 900,
    deviceScaleFactor: 1, mobile: false, screenWidth: 1440, screenHeight: 900 });
  await screenshot(label + "-1440-dark.png");
  await send("Emulation.setEmulatedMedia", { media: "print" });
  const print = await evaluate("({qr: getComputedStyle(document.querySelector('.catalog-print-qr')).display, form: getComputedStyle(document.querySelector('.catalog-form')).display})");
  await send("Emulation.setEmulatedMedia", { media: "screen" });
  await evaluate("document.querySelector('.catalog-service-actions button')?.click()");
  const dialogOpened = await evaluate("!!document.querySelector('[role=dialog]')");
  await send("Input.dispatchKeyEvent", { type: "keyDown", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 });
  await send("Input.dispatchKeyEvent", { type: "keyUp", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 });
  const dialogClosed = await evaluate("!document.querySelector('[role=dialog]')");
  const checks = await evaluate([
    "(() => ({",
    "theme: document.querySelector('.catalog')?.dataset.theme,",
    "header: !!document.querySelector('.catalog header, .catalog nav, .catalog footer'),",
    "newsShell: !!document.querySelector('.site-header, .site-footer, .mobile-bottom-nav'),",
    "services: document.querySelectorAll('.catalog-service').length,",
    "platform: !!document.querySelector('#catalog-platform'),",
    "qr: !!document.querySelector('.catalog-qr img'),",
    "qrSource: document.querySelector('.catalog-qr img')?.getAttribute('src'),",
    "qrLoaded: !!document.querySelector('.catalog-qr img')?.naturalWidth,",
    "shareControl: !!document.querySelector('.catalog-contact-links button'),",
    "fixedControls: [...document.querySelectorAll('.catalog *')].filter(el => getComputedStyle(el).position === 'fixed').length,",
    "canonical: document.querySelector('link[rel=canonical]')?.href,",
    "imageFailures: [...document.querySelectorAll('.catalog img')].filter((img) => img.complete && img.naturalWidth === 0).map((img) => img.src)",
    "}))()",
  ].join("\n"));
  checks.dialogOpened = dialogOpened;
  checks.dialogClosedByEscape = dialogClosed;
  checks.landscape = landscape;
  checks.print = print;
  checks.performance = await evaluate([
    "(() => {",
    "const nav = performance.getEntriesByType('navigation')[0];",
    "const paints = performance.getEntriesByType('paint');",
    "const resources = performance.getEntriesByType('resource');",
    "return { domContentLoadedMs: Math.round(nav?.domContentLoadedEventEnd || 0),",
    "loadMs: Math.round(nav?.loadEventEnd || 0),",
    "firstContentfulPaintMs: Math.round(paints.find(p => p.name === 'first-contentful-paint')?.startTime || 0),",
    "resourceCount: resources.length,",
    "transferBytes: resources.reduce((n,r)=>n+(r.transferSize || 0),0) };",
    "})()",
  ].join("\n"));
  fs.writeFileSync(path.join(output, label + "-browser-results.json"),
    JSON.stringify({ url, results, checks }, null, 2));
  console.log(JSON.stringify({ checks, failures: results.filter((item) =>
    item.scrollWidth > item.viewport || item.offenders.length), results }, null, 2));
} finally {
  for (const item of pending.values()) item.reject(new Error("Browser closed"));
  ws?.close();
  child.kill();
}
