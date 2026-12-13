import * as assert from "assert";
import * as fs from "fs";
import * as os from "os";
import * as path from "path";
import * as vscode from "vscode";

/**
 * Fail-closed PATH trap: if the extension ever fell back to the bare
 * `ktav-lsp` name (PATH discovery), the OS would execute this sentinel
 * instead of a real server — it records the invocation to `markerPath`
 * and exits non-zero, so no diagnostics could come from it. The suite
 * asserts, after diagnostics arrive, that the marker was NEVER written.
 * Combined with the facts asserted below — every configuration scope for
 * `ktav.server.path` unset, the effective value exactly "", no
 * `KTAV_LSP_PATH` (which the resolver never reads anyway), and the trap
 * already on PATH *before* the document is opened — no external absolute
 * path can enter the resolution. A direct replay of the installed VSIX's
 * own resolver immediately before the launch confirms the inputs feeding
 * the server start. Finally, the strongest evidence: after a diagnostic
 * arrives from the fixture (so the server is demonstrably alive), the suite
 * scans Linux /proc directly (no subprocesses) for a process whose
 * `/proc/<pid>/exe` realpath is EXACTLY the bundled VSIX binary and whose
 * ancestor chain runs through this extension host's own PID. That proves
 * the actual launched executable is the bundled VSIX binary and that it is
 * a child of this very test process, closing the loop the resolver replay
 * alone cannot.
 */
function installPathTrap(markerPath: string): { trapDir: string; restore: () => void } {
  const trapDir = fs.mkdtempSync(path.join(os.tmpdir(), "ktav-vsix-path-trap-"));
  const trap = path.join(trapDir, "ktav-lsp");
  fs.writeFileSync(
    trap,
    [
      "#!/bin/sh",
      `printf 'invoked %s\\n' "$0" >> "${markerPath.replace(/"/g, '\\"')}"`,
      "exit 97",
      "",
    ].join("\n"),
  );
  fs.chmodSync(trap, 0o755);
  const previousPath = process.env.PATH ?? "";
  process.env.PATH = `${trapDir}${path.delimiter}${previousPath}`;
  return {
    trapDir,
    restore: () => {
      process.env.PATH = previousPath;
      fs.rmSync(trapDir, { recursive: true, force: true });
    },
  };
}

/**
 * Parent PID from `/proc/<pid>/stat`. `comm` may contain spaces and
 * parentheses, so everything up to and including the LAST `)` is skipped
 * before field parsing (state, then ppid).
 */
function statParentPid(statContent: string): number | null {
  const close = statContent.lastIndexOf(")");
  if (close === -1) return null;
  const fields = statContent.slice(close + 1).trimStart().split(" ");
  const ppid = Number.parseInt(fields[1] ?? "", 10);
  return Number.isInteger(ppid) && ppid > 0 ? ppid : null;
}

/** Walk the parent chain (bounded) looking for the target PID; vanish,
 *  permission, or parse failures simply end that walk. */
function procHasAncestor(pid: number, target: number): boolean {
  let current: number | null = pid;
  for (let depth = 0; current !== null && current > 1 && depth < 64; depth++) {
    if (current === target) return true;
    try {
      current = statParentPid(fs.readFileSync(`/proc/${current}/stat`, "utf8"));
    } catch {
      return false;
    }
  }
  return false;
}

/**
 * Bounded poll (no subprocesses, Node fs only) for a live process whose
 * executable realpath is EXACTLY `expectedExe` and which is a descendant of
 * this process. Fail closed if /proc is unavailable or no such process
 * appears within the deadline — the smoke runs on Ubuntu CI only.
 */
async function assertBundledServerIsOwnedChild(expectedExe: string): Promise<void> {
  assert.strictEqual(process.platform, "linux", "/proc observation requires Linux CI");
  let procListed = false;
  try {
    procListed = fs.readdirSync("/proc").length > 0;
  } catch {
    // handled below
  }
  assert.ok(procListed, "/proc is unavailable: cannot prove the launched server executable; failing closed");
  const deadline = Date.now() + 15_000;
  for (;;) {
    let entries: string[] = [];
    try {
      entries = fs.readdirSync("/proc");
    } catch {
      // transient; retried until deadline
    }
    for (const entry of entries) {
      const pid = Number.parseInt(entry, 10);
      if (!Number.isInteger(pid) || pid <= 0 || pid === process.pid) continue;
      let exeLink: string;
      try {
        exeLink = fs.readlinkSync(`/proc/${entry}/exe`);
      } catch {
        continue; // vanished, zombie, or permission denied
      }
      let exeReal: string;
      try {
        exeReal = fs.realpathSync(exeLink);
      } catch {
        continue;
      }
      if (exeReal !== expectedExe) continue;
      if (procHasAncestor(pid, process.pid)) return;
    }
    if (Date.now() >= deadline) {
      throw new Error(
        "no running process with the bundled VSIX server executable is a descendant of this extension host",
      );
    }
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
}

function waitForDiagnostic(uri: vscode.Uri, timeoutMs: number): Promise<readonly vscode.Diagnostic[]> {
  return new Promise((resolve, reject) => {
    const timeout = setTimeout(() => {
      subscription.dispose();
      reject(new Error("timed out waiting for Ktav diagnostic on the fixture document"));
    }, timeoutMs);
    const subscription = vscode.languages.onDidChangeDiagnostics((event) => {
      if (!event.uris.some((changed) => changed.toString() === uri.toString())) return;
      const diagnostics = vscode.languages.getDiagnostics(uri);
      if (diagnostics.length === 0) return;
      clearTimeout(timeout);
      subscription.dispose();
      resolve(diagnostics);
    });
    const existing = vscode.languages.getDiagnostics(uri);
    if (existing.length > 0) {
      clearTimeout(timeout);
      subscription.dispose();
      resolve(existing);
    }
  });
}

export async function run(): Promise<void> {
  const expectedVersion = process.env.KTAV_VSIX_EXPECTED_VERSION;
  const extensionsDir = process.env.KTAV_VSIX_EXTENSIONS_DIR;
  const fixture = process.env.KTAV_VSIX_FIXTURE;
  assert.ok(expectedVersion && extensionsDir && fixture, "smoke inputs missing");
  assert.strictEqual(process.env.KTAV_LSP_PATH, undefined);
  assert.strictEqual(process.env.NODE_PATH, undefined);
  const extension = vscode.extensions.getExtension("ktav-lang.ktav");
  assert.ok(extension, "installed ktav-lang.ktav not found");
  assert.strictEqual(extension.packageJSON.version, expectedVersion);
  const installedRoot = fs.realpathSync(extension.extensionPath);
  const isolatedRoot = fs.realpathSync(extensionsDir);
  assert.ok(installedRoot.startsWith(isolatedRoot + path.sep), `not installed from VSIX: ${installedRoot}`);
  const config = vscode.workspace.getConfiguration("ktav").inspect<string>("server.path");
  assert.strictEqual(config?.globalValue, undefined);
  assert.strictEqual(config?.workspaceValue, undefined);
  assert.strictEqual(config?.workspaceFolderValue, undefined);
  assert.strictEqual(config?.defaultValue, "");
  // `extension.ts` reads the setting via `ConfigurationTarget.get()` — the
  // effective value, not any single scope. With every user scope unset and
  // the declared default "", assert the effective value directly so an
  // unexpected machine/profile-scoped injection cannot slip through.
  assert.strictEqual(
    vscode.workspace.getConfiguration("ktav").get<string>("server.path"),
    "",
    "effective ktav.server.path must be empty for bundled-binary resolution to be provable",
  );
  const binary = path.join(installedRoot, "bin", "linux-x64", "ktav-lsp");
  fs.accessSync(binary, fs.constants.X_OK);

  // Replay the resolution with the installed extension's own compiled
  // resolver (`out/discovery.js` ships in the VSIX per .vscodeignore) and
  // the exact dependencies `extension.ts` injects. Given the facts asserted
  // above (effective setting "", binary exists), the resolver is
  // deterministic, so this proves the extension resolved the bundled VSIX
  // binary — not any external absolute path — without needing the
  // (unavailable) OutputChannel content API. The resolver reads only
  // configuration, filesystem, and platform/path — never the environment —
  // so environment overrides cannot influence it.
  const discovery: {
    resolveServerPath: (deps: {
      getServerPathSetting: () => string;
      existsSync: (p: string) => boolean;
      platform: NodeJS.Platform;
      arch: NodeJS.Architecture;
      extensionPath: string;
    }) => string;
  } = require(path.join(installedRoot, "out", "discovery.js"));
  const replayed = discovery.resolveServerPath({
    getServerPathSetting: () =>
      vscode.workspace.getConfiguration("ktav").get<string>("server.path") ?? "",
    existsSync: fs.existsSync,
    platform: process.platform,
    arch: process.arch,
    extensionPath: extension.extensionPath,
  });
  assert.strictEqual(
    replayed,
    binary,
    `installed extension would resolve "${replayed}", not the bundled VSIX binary`,
  );
  for (const directory of (process.env.PATH ?? "").split(path.delimiter)) {
    assert.ok(!fs.existsSync(path.join(directory, "ktav-lsp")), "ambient ktav-lsp would mask failed discovery");
  }

  const markerPath = path.join(
    fs.mkdtempSync(path.join(os.tmpdir(), "ktav-vsix-trap-marker-")),
    "trap-invoked",
  );
  const trap = installPathTrap(markerPath);
  try {
    // Re-run the exact resolver replay with the trap already on PATH and
    // immediately before `openTextDocument` (which triggers activation and
    // the server launch). Since the resolver reads only configuration, the
    // filesystem, and platform/path — never the environment — this proves
    // the resolution inputs feeding the imminent server start are still
    // the bundled VSIX binary, under the very PATH that the launch itself
    // will inherit.
    // The resolver replay only closes the resolution *inputs*; the /proc
    // observation below the diagnostic assertions additionally proves the
    // actually launched executable and its ownership by this process.
    const replayedUnderTrap = discovery.resolveServerPath({
      getServerPathSetting: () =>
        vscode.workspace.getConfiguration("ktav").get<string>("server.path") ?? "",
      existsSync: fs.existsSync,
      platform: process.platform,
      arch: process.arch,
      extensionPath: extension.extensionPath,
    });
    assert.strictEqual(
      replayedUnderTrap,
      binary,
      `installed extension would resolve "${replayedUnderTrap}", not the bundled VSIX binary, at launch time`,
    );
    const uri = vscode.Uri.file(fixture);
    const diagnostic = waitForDiagnostic(uri, 25_000);
    const document = await vscode.workspace.openTextDocument(uri);
    await vscode.window.showTextDocument(document);
    assert.strictEqual(document.languageId, "ktav");
    const received = await diagnostic;
    assert.ok(extension.isActive, "installed extension did not activate");
    assert.strictEqual(received.length, 1);
    assert.strictEqual(received[0].source, "ktav");
    assert.strictEqual(received[0].severity, vscode.DiagnosticSeverity.Error);
    assert.match(received[0].message, /\bBadEscapeSequence\b/);
    assert.ok(received[0].range.isEqual(new vscode.Range(0, 12, 0, 14)));
    assert.strictEqual(document.getText(received[0].range), "\\t");
    assert.strictEqual(
      fs.existsSync(markerPath),
      false,
      "PATH trap ktav-lsp was invoked: extension fell back to PATH discovery instead of the bundled VSIX binary",
    );
    // While the IDE extension host and the language server are still alive,
    // observe /proc directly: the launched server executable must be the
    // bundled VSIX binary and must belong to this extension host's process
    // tree. A different working LSP copy yields a different exe realpath;
    // a PATH sentinel never produced this diagnostic; and a binary launched
    // outside this test process fails the ancestor check.
    await assertBundledServerIsOwnedChild(binary);
  } finally {
    trap.restore();
    fs.rmSync(path.dirname(markerPath), { recursive: true, force: true });
  }
}
