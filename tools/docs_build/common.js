// Shared by the Node documentation tools: the project folder and the Chrome executable.
const fs = require("fs");
const path = require("path");

const ROOT = path.resolve(__dirname, "..", "..");      // the project folder (tools/docs_build/../..)
const REPORT_COMMIT = "4200534";  // the source the report prints (v1.0.1: bc75e51's gameplay code, shorter comments)

// Chrome (or Chromium) for puppeteer-core: CHROME_PATH if set, else the usual install places.
function findChrome() {
  const env = process.env;
  const candidates = [
    env.CHROME_PATH,
    env.PROGRAMFILES && path.join(env.PROGRAMFILES, "Google", "Chrome", "Application", "chrome.exe"),
    env["PROGRAMFILES(X86)"] && path.join(env["PROGRAMFILES(X86)"], "Google", "Chrome", "Application", "chrome.exe"),
    env.LOCALAPPDATA && path.join(env.LOCALAPPDATA, "Google", "Chrome", "Application", "chrome.exe"),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
  ].filter(Boolean);
  const found = candidates.find((file) => fs.existsSync(file));
  if (!found) throw new Error("Chrome was not found. Set CHROME_PATH to the Chrome or Chromium executable.");
  return found;
}

// "--name value" options after the positional arguments.
function option(args, name, fallback) {
  const at = args.indexOf(name);
  return at >= 0 && at + 1 < args.length ? args[at + 1] : fallback;
}

module.exports = { ROOT, REPORT_COMMIT, findChrome, option };
