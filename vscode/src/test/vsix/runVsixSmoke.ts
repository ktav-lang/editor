import * as assert from "assert";
import * as fs from "fs";
import * as os from "os";
import * as path from "path";
import { promisify } from "util";
import { execFile } from "child_process";
import {
  downloadAndUnzipVSCode,
  resolveCliPathFromVSCodeExecutablePath,
  runTests,
} from "@vscode/test-electron";

async function main(): Promise<void> {
  const vsix = process.argv[2];
  assert.ok(vsix && path.isAbsolute(vsix), "pass absolute validated VSIX path");
  const root = path.resolve(__dirname, "..", "..", "..");
  const manifest = JSON.parse(fs.readFileSync(path.join(root, "package.json"), "utf8"));
  const fixture = path.resolve(
    root, "..", "spec", "versions", "0.9", "tests", "invalid",
    "bad_escape", "escape_t_not_recognised.ktav",
  );
  const temp = fs.mkdtempSync(path.join(os.tmpdir(), "ktav-vsix-smoke-"));
  const extensionsDir = path.join(temp, "extensions");
  const userDataDir = path.join(temp, "user-data");
  const fixtureCopy = path.join(temp, "escape_t_not_recognised.ktav");
  fs.mkdirSync(extensionsDir);
  fs.mkdirSync(userDataDir);
  fs.copyFileSync(fixture, fixtureCopy);

  try {
    const executable = await downloadAndUnzipVSCode();
    const cli = resolveCliPathFromVSCodeExecutablePath(executable);
    const runCli = promisify(execFile);
    await runCli(cli, [
      "--install-extension", vsix,
      `--extensions-dir=${extensionsDir}`,
      `--user-data-dir=${userDataDir}`,
      "--force",
    ], { timeout: 60_000 });
    const env = { ...process.env };
    delete env.KTAV_LSP_PATH;
    delete env.NODE_PATH;
    // Defensive: the release job exports Marketplace/Open VSX publish
    // tokens at job level; the downloaded IDE must never see them.
    delete env.VSCE_PAT;
    delete env.OVSX_PAT;
    await runTests({
      vscodeExecutablePath: executable,
      extensionDevelopmentPath: path.join(root, "src", "test", "vsix", "driver"),
      extensionTestsPath: path.join(__dirname, "vsixSmokeSuite.js"),
      extensionTestsEnv: {
        ...env,
        KTAV_LSP_PATH: undefined,
        NODE_PATH: undefined,
        KTAV_VSIX_EXPECTED_VERSION: manifest.version,
        KTAV_VSIX_EXTENSIONS_DIR: extensionsDir,
        KTAV_VSIX_FIXTURE: fixtureCopy,
      },
      // The fixture is NOT passed as a launch arg on purpose: opening it
      // before the suite runs would let the extension activate (and possibly
      // launch the language server) before the suite installs the fail-closed
      // PATH trap. The suite opens the document itself, after the trap.
      launchArgs: [
        `--extensions-dir=${extensionsDir}`,
        `--user-data-dir=${userDataDir}`,
        // Same xvfb stall guard as runTest.ts.
        "--disable-gpu",
        "--disable-dev-shm-usage",
      ],
    });
  } finally {
    fs.rmSync(temp, { recursive: true, force: true });
  }
}

void main().catch((error) => {
  console.error("VSIX smoke failed:", error);
  process.exitCode = 1;
});
