#!/usr/bin/env python3
# /// SPDX-License-Identifier: MIT OR Apache-2.0
"""Consumer smoke for the FINAL IntelliJ plugin ZIP (issue #284).

Proves real end-user behaviour, not archive structure:

  1. Takes a CI-managed, trusted IntelliJ IDEA installation. It NEVER
     downloads an IDE from the network: an unpinned download would allow an
     attacker-substituted binary to be executed, which is strictly weaker
     than the artifact checks this gate otherwise performs.

     Resolution order (fail-closed):
       a. `KTAV_SMOKE_IDE_DIR` — explicit override, must contain
          `bin/idea.sh`;
       b. otherwise the IDE distribution that the Gradle build ALREADY
          resolved (`intellijIdeaCommunity("2024.3")` in
          `intellij/build.gradle.kts`, version pinned again by the release
          workflow through `KTAV_SMOKE_IDE_VERSION`) is located inside the
          current `GRADLE_USER_HOME` cache. The IntelliJ Platform Gradle
          Plugin (2.x) downloads the IDE archive into the Gradle module
          cache (`caches/modules-2/files-2.1/idea/ideaIC/...`) and its
          `ExtractorTransformer` extracts it as a transform output into
          `caches/<gradle>/transforms/<sha>/transformed/ideaIC-<version>/` —
          a full, runnable IDE (tar.gz extraction preserves the executable
          bit of `bin/idea.sh`). Exactly one such directory must match the
          expected product code and version; zero or ambiguous matches fail
          without running anything.
  2. Installs the plugin by unpacking the FINAL plugin ZIP into a clean
     plugin directory (exactly what "Install Plugin from Disk" does).
  3. Runs the real IDE (xvfb) against a project containing a Ktav fixture
     with a known error, with the `server.path` setting EMPTY (factory
     default) and NO `ktav-lsp` reachable via PATH or user override, so the
     only possible server is the binary bundled inside the ZIP.
  4. Waits for the IDE log to prove the full LSP round trip against the
     bundled binary: bundled-path discovery, initialize response, and
     publishDiagnostics carrying the expected `BadEscapeSequence` error.

On timeout only, an optional X11 snapshot records bounded window visibility
and focus categories inside the same Xvfb display. This is diagnostic evidence,
not a root-cause determination or smoke success evidence.

This is a consumer proof: it executes the packaged plugin, not the source
tree, and fails on timeout or on any missing marker.

Fail-closed supply-chain posture: if no trusted IDE directory can be
resolved (override unset/invalid, Gradle cache absent, or ambiguous
candidates), the script exits non-zero WITHOUT running anything.

Usage:
  check_intellij_zip_smoke.py PLUGIN_ZIP              # resolve IDE from
                                                      # the Gradle cache
  KTAV_SMOKE_IDE_DIR=/path/to/idea check_intellij_zip_smoke.py PLUGIN_ZIP
"""

import io
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

START_TIMEOUT = 420  # seconds for the full IDE boot + LSP round trip
# Exact markers, tied to the plugin's own log prefixes (KtavLspClient.kt and
# KtavServerDiscovery.kt). The publishDiagnostics marker alone is NOT proof:
# the JSON payload on that line is parsed and must carry the fixture URI and
# the BadEscapeSequence diagnostic (see parse_diagnostics_line).
# Every record also carries the client's correlation id, `(client=<UUID>)`:
# SIX markers are correlated into ONE session by that id, consumed strictly
# in log order (discovery < resolved command < process start < actual
# ProcessBuilder start < initialize < publishDiagnostics), never
# re-associated across sessions (see find_session_triple). The
# process-start record proves the REAL ProcessBuilder launch used the exact
# same bundled path and client id.
INIT_MARKER = '[Ktav LSP Client] Initialize response received'
DISCOVERY_PREFIX = '[Ktav Discovery] Using bundled path: '
RESOLVED_PREFIX = '[Ktav Discovery] Resolved server command: '
START_PREFIX = '[Ktav LSP Client] Starting process: '
# Printed AFTER the ProcessBuilder launch succeeded (KtavLspClient.kt:
# `log.info("[Ktav LSP Client] Process started: command=$serverCommand PID=...")`),
# so this — unlike the Starting-process record — proves the child process
# was actually created, and carries the exact command it was launched with.
PROCESS_STARTED_RE = re.compile(
    r'\[Ktav LSP Client\] Process started: command=(.*?) PID=([0-9]+) '
    r'\(client=([0-9a-fA-F-]{36})\)\s*$'
)
FALLBACK_MARKER = 'falling back to PATH lookup'
DIAG_LINE_RE = re.compile(
    r'\[Ktav LSP Client\] publishDiagnostics received: (.*?) \(client=([0-9a-fA-F-]{36})\)'
)
CLIENT_ID_RE = re.compile(r'\(client=([0-9a-fA-F-]{36})\)')
DIAGNOSTIC_EVIDENCE = 'BadEscapeSequence'
FIXTURE_SOURCE = Path('spec/versions/0.9/tests/invalid/bad_escape/escape_t_not_recognised.ktav')
# Must match the `intellijIdeaCommunity(...)` dependency in
# intellij/build.gradle.kts; the release workflow pins the same value.
IDE_GRADLE_VERSION = os.environ.get('KTAV_SMOKE_IDE_VERSION', '2024.3').strip()


def die(message):
    raise SystemExit(f'intellij zip smoke: {message}')


def _product_info(ide_dir):
    """Read (productCode, version) from the extracted IDE metadata."""
    import json
    info = ide_dir / 'product-info.json'
    if not info.is_file():
        return None
    try:
        data = json.loads(info.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return data.get('productCode'), data.get('version')


def resolve_ide_from_gradle_cache():
    """Locate the runnable IDE that the Gradle build already resolved.

    Evidence chain, no network and no hardcoded runner paths:
      * the release job runs `./gradlew ... verifyPlugin buildPlugin` before
        this script, so `intellijIdeaCommunity("KTAV_SMOKE_IDE_VERSION")`
        was resolved into the current GRADLE_USER_HOME;
      * the IntelliJ Platform Gradle Plugin's ExtractorTransformer leaves
        the extracted, runnable IDE under
        `caches/<gradleVersion>/transforms/<sha>/transformed/ideaIC-<version>/`.
    """
    if not IDE_GRADLE_VERSION:
        die('KTAV_SMOKE_IDE_VERSION is empty')
    gradle_user_home = os.environ.get('GRADLE_USER_HOME', '').strip()
    cache_root = (Path(gradle_user_home) if gradle_user_home else Path.home() / '.gradle') / 'caches'
    if not cache_root.is_dir():
        die(
            f'Gradle cache not found at {cache_root}: the release build must '
            'run Gradle (verifyPlugin/buildPlugin) before the smoke so the '
            'IDE dependency is resolved and extracted locally'
        )
    expected_name = f'ideaIC-{IDE_GRADLE_VERSION}'
    candidates = [
        path
        for path in cache_root.glob('*/transforms/*/transformed/*')
        if path.is_dir() and path.name == expected_name and (path / 'bin/idea.sh').is_file()
    ]
    if not candidates:
        die(
            f'no extracted {expected_name} with bin/idea.sh found under '
            f'{cache_root}/*/transforms/*/transformed/: refusing to download '
            'an IDE from the network; ensure the Gradle build ran first '
            'against the same GRADLE_USER_HOME'
        )
    # Gradle may keep several transform outputs of the same archive; accept
    # them only while they are demonstrably the same IDE.
    fingerprints = {(path / 'product-info.json').read_bytes() for path in candidates}
    if len(fingerprints) > 1:
        die(
            f'ambiguous {expected_name} candidates in the Gradle cache: '
            f'{candidates} (differing product-info.json)'
        )
    ide_dir = sorted(candidates)[0].resolve()
    product = _product_info(ide_dir)
    if product != ('IC', IDE_GRADLE_VERSION):
        die(
            f'cached IDE {ide_dir} reports product/version {product}, '
            f'expected ("IC", "{IDE_GRADLE_VERSION}")'
        )
    if not os.access(ide_dir / 'bin/idea.sh', os.X_OK):
        die(f'cached IDE {ide_dir} has a non-executable bin/idea.sh')
    return ide_dir


def resolve_trusted_ide():
    """Locate the trusted IDE: explicit override first, Gradle cache second.

    Fails closed if neither yields exactly one runnable IDE.
    """
    value = os.environ.get('KTAV_SMOKE_IDE_DIR', '').strip()
    if value:
        ide_dir = Path(value).resolve()
        if not ide_dir.is_dir():
            die(f'KTAV_SMOKE_IDE_DIR is not a directory: {ide_dir}')
        if not (ide_dir / 'bin/idea.sh').is_file():
            die(f'KTAV_SMOKE_IDE_DIR lacks bin/idea.sh: {ide_dir}')
        return ide_dir
    return resolve_ide_from_gradle_cache()


def extract_zip(plugin_zip, destination):
    destination.mkdir(parents=True)
    with zipfile.ZipFile(plugin_zip) as archive:
        names = archive.namelist()
        for name in names:
            parts = Path(name).parts
            if (
                name.startswith('/') or '..' in parts or '\\' in name
                or ':' in name.split('/')[0]
            ):
                die('plugin zip contains unsafe paths')
        binaries = [name for name in names if re.fullmatch(r'[^/]*/lib/bin/linux-x64/ktav-lsp', name)]
        if len(binaries) != 1:
            die(f'plugin zip must bundle exactly one linux-x64 LSP binary, got {binaries}')
        # The plugin descriptor lives INSIDE a plugin JAR (ci/
        # check-intellij-distribution.py counts descriptors only via
        # `member.filename == 'META-INF/plugin.xml'` while reading nested
        # JAR members), not at the plugin-root top level. Some plugin
        # distributions ship additional dependency JARs under lib/, so the
        # valid condition is exactly ONE META-INF/plugin.xml descriptor
        # across ALL candidate JARs, not exactly one JAR. Validate the
        # nested JARs statically here, before extraction.
        jars = [name for name in names if re.fullmatch(r'[^/]*/lib/[^/]+\.jar', name)]
        if not jars:
            die('plugin zip must contain at least one JAR under <plugin-root>/lib/')
        descriptor_jar = None
        total_descriptors = 0
        for jar_name in jars:
            descriptor_count = 0
            try:
                with zipfile.ZipFile(io.BytesIO(archive.read(jar_name))) as jar:
                    descriptor_count = sum(
                        1 for info in jar.infolist()
                        if info.filename == 'META-INF/plugin.xml'
                    )
            except zipfile.BadZipFile as error:
                die(f'plugin JAR {jar_name} is not a readable zip: {error}')
            if descriptor_count:
                total_descriptors += descriptor_count
                descriptor_jar = jar_name
        if total_descriptors != 1 or descriptor_jar is None:
            die(
                'plugin zip must contain exactly one META-INF/plugin.xml '
                f'descriptor across all lib JARs, got {total_descriptors} in {jars}'
            )
        jar_name = descriptor_jar
        binary_name = binaries[0]
        # Fail closed on the shipped artifact itself: the binary inside the
        # final plugin ZIP must already carry at least one POSIX execute
        # permission bit. chmod-ing it here would mask a broken release
        # artifact, so never substitute for what was actually packaged.
        mode = archive.getinfo(binary_name).external_attr >> 16
        if not mode & 0o111:
            die(
                f'bundled LSP binary {binary_name} in plugin zip has no POSIX '
                f'execute bit (mode {oct(mode)})'
            )
        archive.extractall(destination)
        bundled = destination / binary_name
        if not bundled.is_file():
            die('bundled LSP binary missing after extraction')
        # Restore exactly the permission mode declared in the ZIP (never a
        # forced 755), then verify executability end to end.
        bundled.chmod(mode & 0o777)
        if not os.access(bundled, os.X_OK):
            die(
                f'bundled LSP binary {binary_name} is not executable after '
                f'extraction (mode {oct(mode & 0o777)})'
            )
    # The installed plugin root is the single top-level directory.
    top = [path for path in destination.iterdir() if path.is_dir()]
    if len(top) != 1:
        die(f'plugin zip must contain exactly one plugin root, got {[p.name for p in top]}')
    plugin_root = top[0]
    return plugin_root, jar_name.split('/', 1)[1]  # JAR path under plugin root


def _client_id(line):
    """Extract the `(client=<UUID>)` correlation id from a log line."""
    match = CLIENT_ID_RE.search(line)
    return match.group(1) if match else None


def _suffixed_record(line, prefix):
    """Parse `<prefix><value> (client=<UUID>)` at end-of-line.

    Returns (value, client_id) or (None, None) when the line does not carry
    this marker or lacks the correlation suffix. The suffix is anchored to
    the end of the line so a value that merely contains a `(client=...)`
    substring cannot be confused with the correlation id.
    """
    pattern = re.compile(
        re.escape(prefix) + r'(.*?) \(client=([0-9a-fA-F-]{36})\)\s*$'
    )
    match = pattern.search(line)
    if not match:
        return None, None
    return match.group(1).strip(), match.group(2)


def parse_diagnostics_line(line, fixture_uri):
    """Parse one `publishDiagnostics received: <JSON> (client=<UUID>)` line.

    Returns (matching diagnostic or None, correlation id or None). A line
    whose JSON payload is truncated mid-write fails json.loads and simply
    yields (None, None): the poll loop keeps waiting for a complete line
    instead of accepting partial proof.
    """
    match = DIAG_LINE_RE.search(line)
    if not match:
        return None, None
    client_id = match.group(2)
    try:
        params = json.loads(match.group(1))
        if not isinstance(params, dict):
            return None, client_id
    except ValueError:
        return None, client_id  # incomplete/truncated JSON: not evidence yet
    if params.get('uri') != fixture_uri:
        return None, client_id  # diagnostics for some other file are irrelevant
    diagnostics = params.get('diagnostics')
    if not isinstance(diagnostics, list):
        return None, client_id
    # The static publisher (lsp/src/diagnostics.rs) puts kind.to_string()
    # into the message; the JSON `code` field may be absent, so match on the
    # message name and the exact range in the fixture.
    for diagnostic in diagnostics:
        # In this ASCII fixture only the two bytes of the invalid escape are wrong.
        if (isinstance(diagnostic, dict)
                and DIAGNOSTIC_EVIDENCE in str(diagnostic.get('message', ''))
                and diagnostic.get('range') == {'start': {'line': 0, 'character': 12},
                                                'end': {'line': 0, 'character': 14}}):
            return diagnostic, client_id
    return None, client_id


def find_session_triple(lines, expected_bundled, fixture_uri):
    """Correlate ONE client session's ordered record chain by their
    `(client=<UUID>)` ids, scanning line-by-line with per-session state.

    The required chain, strictly in file order, all with the SAME id:

      1. `[Ktav Discovery] Using bundled path: <path>` — the path resolves
         exactly to the binary installed from the plugin ZIP;
      2. `[Ktav Discovery] Resolved server command: <cmd>` — the exact same
         path. EVERY resolved-command record is parsed (not just the one
         after the bundled marker): any record naming a different command is
         fatal, because with factory settings (empty server.path, no ambient
         ktav-lsp) the only possible resolution is the bundled binary;
      3. `[Ktav LSP Client] Starting process: <cmd>` — the launch intent,
         with the exact same path and the same id;
      4. `[Ktav LSP Client] Process started: command=<cmd> PID=<decimal>` —
         printed after ProcessBuilder succeeds (KtavLspClient.kt), so this
         is the actual child-process proof. Must occur after (3) and before
         (5), with the same id, a positive decimal PID, and the exact same
         path in its command field;
      5. `[Ktav LSP Client] Initialize response received`;
      6. a `publishDiagnostics` record with the fixture URI and the
         BadEscapeSequence diagnostic.

    Fail-closed flow: BEFORE any session correlation, ONE full scan of the
    whole `lines` snapshot checks FALLBACK_MARKER — a fallback anywhere in
    the already-read snapshot is fatal even if a complete success chain
    appears earlier, so no success can ever be returned past a fallback.
    The per-session scan then reads EVERY line with no early return: the
    six-record evidence tuple is returned only after the entire snapshot
    has been consumed, so a late fatal record can never be skipped by an
    earlier success.

    The scan maintains per-session states keyed by client id, so unrelated
    incomplete clients (other ids) are allowed to appear and are simply
    tracked separately; only a fully valid chain succeeds. Sessions whose
    chain breaks (discovery/resolved/starting/started/init/diag record for
    the same id out of order or with mismatched data) are dropped and never
    complete — such a record can never become proof, and dropping (never
    accepting out-of-order evidence) fails closed; any fallback record
    anywhere is fatal and is checked before and during the scan.

    Any chain record that lacks a correlation id is fatal. A session id
    missing on its target chain path (init / actual process start /
    delivered diagnostic for a session already awaiting them) means that
    session simply never completes — the poll loop keeps waiting until the
    timeout, i.e. fail closed. Records are never reordered or re-associated
    across sessions. Returns
    (discovery_line, resolved_line, starting_line, started_line, init_line,
    diag) or None while no complete chain exists in the whole snapshot
    (the poll loop keeps waiting; the timeout failure below is the fatal
    "no successful chain exists" case).
    """
    # Fallback outranks any success markers anywhere in the log: the
    # discovery log may contain a complete success chain AND later fall
    # back, so this SEPARATE full-snapshot scan MUST run before any session
    # correlation and before any success return.
    for line in lines:
        if FALLBACK_MARKER in line:
            die('plugin fell back to PATH lookup: bundled binary was not used')

    # Per-session progress: client id -> dict with the pending chain state.
    # stage 0: awaiting resolved command, 1: awaiting process start,
    # 2: awaiting actual ProcessBuilder start (PID record),
    # 3: awaiting initialize response, 4: awaiting matching diagnostics.
    sessions = {}
    completed = None
    for line in lines:

        # Every resolved-command record must name the exact bundled binary:
        # parse each one, regardless of which session it belongs to.
        resolved, resolved_client = _suffixed_record(line, RESOLVED_PREFIX)
        if resolved is not None:
            if resolved_client is None:
                die('resolved-server-command record lacks a (client=<UUID>) correlation id')
            if Path(resolved).resolve() != expected_bundled:
                die(
                    f'resolved server command {resolved} is not the '
                    f'binary installed from the plugin zip '
                    f'({expected_bundled})'
                )
            state = sessions.get(resolved_client)
            if state is not None and state['stage'] == 0:
                state['stage'] = 1
                state['resolved_line'] = line
            elif state is not None:
                # Resolved record for the same id out of order: never proof.
                sessions.pop(resolved_client, None)
            continue

        discovery, discovery_client = _suffixed_record(line, DISCOVERY_PREFIX)
        if discovery is not None:
            if discovery_client is None:
                die('discovery record lacks a (client=<UUID>) correlation id')
            # Exact bundled path: the marker's path must resolve to the
            # binary unpacked from the FINAL plugin ZIP into the install
            # dir, not to some ambient ktav-lsp elsewhere on the machine.
            if Path(discovery).resolve() != expected_bundled:
                die(
                    f'discovered bundled path {discovery} is not the '
                    f'binary installed from the plugin zip '
                    f'({expected_bundled})'
                )
            # A fresh bundled discovery (re)starts this session's chain.
            sessions[discovery_client] = {
                'stage': 0, 'discovery_line': line, 'resolved_line': None,
                'starting_line': None, 'started_line': None,
                'init_line': None,
            }
            continue

        starting, starting_client = _suffixed_record(line, START_PREFIX)
        if starting is not None:
            if starting_client is None:
                die('process-start record lacks a (client=<UUID>) correlation id')
            state = sessions.get(starting_client)
            if state is not None and state['stage'] == 1:
                if Path(starting).resolve() != expected_bundled:
                    die(
                        f'process launched with command {starting} instead of '
                        f'the bundled binary ({expected_bundled})'
                    )
                state['stage'] = 2
                state['starting_line'] = line
            elif state is not None:
                # Starting record for the same id out of order: never proof.
                sessions.pop(starting_client, None)
            continue

        started_match = PROCESS_STARTED_RE.search(line)
        if started_match is not None:
            started_command, pid_text, started_client = (
                started_match.group(1), started_match.group(2), started_match.group(3),
            )
            pid = int(pid_text)
            if pid <= 0:
                die(f'process-start record carries a non-positive PID: {pid_text}')
            if Path(started_command).resolve() != expected_bundled:
                die(
                    f'process actually started with command {started_command} '
                    f'instead of the bundled binary ({expected_bundled})'
                )
            state = sessions.get(started_client)
            if state is not None and state['stage'] == 2:
                # This record is printed after ProcessBuilder succeeded
                # (KtavLspClient.kt), and it is required to appear strictly
                # after the Starting-process record (stage 2) and strictly
                # before initialize (stage 3), by construction of the chain.
                state['stage'] = 3
                state['started_line'] = line
            elif state is not None:
                # Started record for the same id out of order: never proof.
                sessions.pop(started_client, None)
            continue

        if INIT_MARKER in line:
            client_id = _client_id(line)
            if client_id is None:
                die('initialize-response record lacks a (client=<UUID>) correlation id')
            state = sessions.get(client_id)
            if state is not None and state['stage'] == 3:
                state['stage'] = 4
                state['init_line'] = line
            elif state is not None:
                # Initialize for the same id out of order: never proof.
                sessions.pop(client_id, None)
            continue

        diag, diag_client = parse_diagnostics_line(line, fixture_uri)
        if diag is not None:
            if diag_client is None:
                die('publishDiagnostics record lacks a (client=<UUID>) correlation id')
            state = sessions.get(diag_client)
            if state is not None and state['stage'] == 4:
                # Strict causal order is guaranteed by construction: each
                # record was consumed at a strictly increasing index of the
                # same file under the same session id. Still, do NOT return
                # here: finish scanning the whole snapshot first so a later
                # fatal record can never be skipped by an earlier success.
                completed = (
                    state['discovery_line'], state['resolved_line'],
                    state['starting_line'], state['started_line'],
                    state['init_line'], diag,
                )
            elif state is not None:
                # Diagnostics for the same id out of order: never proof.
                sessions.pop(diag_client, None)
    # Success only after the ENTIRE snapshot was consumed (and the fallback
    # scan above found nothing): no record later in the snapshot can
    # invalidate this evidence.
    return completed


# X11 window labels are classified locally and never leave the probe process.
# Only these fixed category names and bounded integer counts enter inventory.
_X11_CATEGORIES = (
    'ide_frame',
    'welcome_first_run',
    'agreement_license',
    'import_config',
    'trust_project',
    'other',
)
_X11_STATUSES = frozenset((
    'available', 'xwininfo_unavailable', 'focus_unavailable', 'query_failed',
))
_X11_COUNT_LIMIT = 100000
_X11_MAX_INSPECTED = 12


def _empty_x11_inventory(status='query_failed'):
    if status not in _X11_STATUSES:
        status = 'query_failed'
    return {
        'status': status,
        'root_window_count': 0,
        'inspected_window_count': 0,
        'visible_window_count': 0,
        'focused_window_count': 0,
        'focused_visible_window_count': 0,
        'categories': {
            category: {'visible_count': 0, 'focused_count': 0}
            for category in _X11_CATEGORIES
        },
    }


def _bounded_x11_count(value):
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return min(max(value, 0), _X11_COUNT_LIMIT)


def _normalise_x11_inventory(value):
    status = value.get('status') if isinstance(value, dict) else None
    inventory = _empty_x11_inventory(status)
    if not isinstance(value, dict):
        return inventory
    for key in (
        'root_window_count', 'inspected_window_count', 'visible_window_count',
        'focused_window_count', 'focused_visible_window_count',
    ):
        inventory[key] = _bounded_x11_count(value.get(key))
    categories = value.get('categories')
    if isinstance(categories, dict):
        for category in _X11_CATEGORIES:
            counts = categories.get(category)
            if isinstance(counts, dict):
                inventory['categories'][category] = {
                    key: _bounded_x11_count(counts.get(key))
                    for key in ('visible_count', 'focused_count')
                }
    return inventory


def _write_x11_inventory(inventory_path, inventory):
    """Atomically write only fixed X11 statuses/categories and bounded counts."""
    temporary = inventory_path.with_name(inventory_path.name + '.tmp')
    try:
        safe_inventory = _normalise_x11_inventory(inventory)
        temporary.write_text(
            json.dumps(safe_inventory, separators=(',', ':')) + '\n',
            encoding='utf-8',
        )
        temporary.replace(inventory_path)
    except OSError:
        try:
            temporary.unlink()
        except OSError:
            pass


def _read_x11_inventory(inventory_path):
    """Read a sanitized X11 snapshot; malformed/missing data stays diagnostic."""
    try:
        return _normalise_x11_inventory(
            json.loads(inventory_path.read_text(encoding='utf-8'))
        )
    except (OSError, ValueError, TypeError, UnicodeError):
        return _empty_x11_inventory('query_failed')


def _classify_x11_window(description):
    """Map ephemeral X11 title/class text to one fixed, non-sensitive enum."""
    text = description.casefold()
    if 'trust' in text and 'project' in text:
        return 'trust_project'
    if any(token in text for token in ('license', 'agreement', 'terms of use')):
        return 'agreement_license'
    if 'import' in text and any(token in text for token in ('config', 'setting')):
        return 'import_config'
    if 'welcome' in text or ('first' in text and 'run' in text):
        return 'welcome_first_run'
    if any(token in text for token in ('intellij', 'jetbrains', 'idea')):
        return 'ide_frame'
    return 'other'


def _x11_capture(command):
    """Run a short X11 query without retaining stderr or exposing failures."""
    try:
        result = subprocess.run(
            command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, encoding='utf-8', errors='replace', timeout=1,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout if result.returncode == 0 else None


def _collect_x11_inventory():
    """Observe root-child visibility/focus; return only fixed categories/counts."""
    xwininfo = shutil.which('xwininfo')
    if xwininfo is None:
        return _empty_x11_inventory('xwininfo_unavailable')
    tree = _x11_capture([xwininfo, '-root', '-tree'])
    if tree is None:
        return _empty_x11_inventory('query_failed')

    # Window IDs and descriptive text exist only in this local frame. They are
    # neither serialized nor returned; inventory stores category counts only.
    candidates = []
    for line in tree.splitlines():
        match = re.match(r'^([ \t]*)(0x[0-9a-fA-F]+)(?:[ \t]+(.*))?$', line)
        if match:
            candidates.append((len(match.group(1)), int(match.group(2), 16), match.group(3) or ''))
    direct_children = []
    if candidates:
        root_child_indent = min(item[0] for item in candidates)
        direct_children = [
            (window_id, _classify_x11_window(description))
            for indent, window_id, description in candidates
            if indent == root_child_indent
        ][: _X11_COUNT_LIMIT]

    inventory = _empty_x11_inventory()
    inventory['root_window_count'] = _bounded_x11_count(len(direct_children))
    categories_by_id = {window_id: category for window_id, category in direct_children}
    # Xvfb need not have an EWMH window manager. Query the X server
    # directly and map a focused child to its top-level ancestor.
    import ctypes as ct
    active_id = None
    focus_available = False
    focus_query_failed = True
    try:
        lib = ct.CDLL('libX11.so.6')
        lib.XOpenDisplay.argtypes = [ct.c_char_p]
        lib.XOpenDisplay.restype = ct.c_void_p
        lib.XGetInputFocus.argtypes = [ct.c_void_p, ct.POINTER(ct.c_ulong), ct.POINTER(ct.c_int)]
        lib.XGetInputFocus.restype = ct.c_int
        lib.XCloseDisplay.argtypes = [ct.c_void_p]
        display = lib.XOpenDisplay(None)
        if display:
            try:
                focused = ct.c_ulong()
                revert = ct.c_int()
                focus_available = True
                if lib.XGetInputFocus(display, ct.byref(focused), ct.byref(revert)):
                    focus_query_failed = False
                    top = None
                    for indent, window_id, _ in candidates:
                        if indent == root_child_indent:
                            top = window_id
                        if window_id == focused.value:
                            active_id = top
                            break
            finally:
                lib.XCloseDisplay(display)
    except (AttributeError, OSError):
        pass

    if active_id in categories_by_id:
        inventory['focused_window_count'] = 1
        inventory['categories'][categories_by_id[active_id]]['focused_count'] = 1

    sampled = direct_children[:_X11_MAX_INSPECTED]
    if active_id in categories_by_id and all(window_id != active_id for window_id, _ in sampled):
        sampled = sampled[:max(_X11_MAX_INSPECTED - 1, 0)] + [(active_id, categories_by_id[active_id])]

    query_failed = False
    visible_ids = set()
    for window_id, category in sampled:
        inventory['inspected_window_count'] += 1
        details = _x11_capture([xwininfo, '-id', str(window_id)])
        if details is None:
            query_failed = True
            continue
        if re.search(r'^\s*Map State:\s*IsViewable\s*$', details, re.MULTILINE):
            inventory['visible_window_count'] += 1
            inventory['categories'][category]['visible_count'] += 1
            visible_ids.add(window_id)
    if active_id in visible_ids:
        inventory['focused_visible_window_count'] = 1

    if query_failed or focus_query_failed:
        inventory['status'] = 'query_failed'
    elif not focus_available:
        inventory['status'] = 'focus_unavailable'
    else:
        inventory['status'] = 'available'
    return _normalise_x11_inventory(inventory)


def _x11_probe(inventory_path, request_path):
    """Child-only X11 probe: query once after the parent signals a timeout."""
    while not request_path.exists():
        time.sleep(0.2)
    try:
        inventory = _collect_x11_inventory()
    except Exception:
        # Never expose command errors, titles, IDs, or other probe details.
        inventory = _empty_x11_inventory('query_failed')
    _write_x11_inventory(inventory_path, inventory)


def _stop_child(child):
    if child is None or child.poll() is not None:
        return
    try:
        child.terminate()
    except ProcessLookupError:
        return
    try:
        child.wait(timeout=3)
    except subprocess.TimeoutExpired:
        child.kill()
        try:
            child.wait(timeout=3)
        except subprocess.TimeoutExpired:
            pass


def _x11_launch(inventory_path, request_path, ide_command):
    """Run the IDE and a dormant probe as children of xvfb-run on one display."""
    environment = dict(os.environ)
    monitor = None
    try:
        monitor = subprocess.Popen(
            [
                sys.executable, str(Path(__file__).resolve()), '_x11-probe',
                str(inventory_path), str(request_path),
            ],
            env=environment, stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    except OSError:
        # Observation is optional; the IDE must still run without a monitor.
        pass
    ide = None
    previous_handlers = {}

    def interrupted(signum, _frame):
        raise SystemExit(128 + signum)

    try:
        for signum in (signal.SIGTERM, signal.SIGINT):
            previous_handlers[signum] = signal.signal(signum, interrupted)
        ide = subprocess.Popen(
            ide_command, env=environment, stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        return ide.wait()
    finally:
        _stop_child(ide)
        _stop_child(monitor)
        for signum, handler in previous_handlers.items():
            signal.signal(signum, handler)


def _request_x11_observation(inventory_path, request_path):
    """Ask the in-display child for one bounded timeout-only snapshot."""
    try:
        request_path.touch(exist_ok=True)
    except OSError:
        return _empty_x11_inventory('query_failed')
    deadline = time.monotonic() + 18
    while time.monotonic() < deadline:
        if inventory_path.is_file():
            return _read_x11_inventory(inventory_path)
        time.sleep(0.1)
    return _read_x11_inventory(inventory_path)



# These log counters describe marker hits, not inferred IDE state.
_EARLY_MARKERS = {
    # Categories only: an exception's message, stack or path is never emitted.
    'ide_plugin_exception': ('pluginexception',),
    'ide_descriptor_error': ('descriptor', 'error'),
    'ide_missing_class': ('classnotfoundexception',),
    'ide_missing_class_definition': ('noclassdeffounderror',),
    'ide_missing_method': ('nosuchmethoderror',),
    'ide_initializer_error': ('exceptionininitializererror',),
    'ide_unsupported_class_version': ('unsupportedclassversionerror',),
    'ide_illegal_access': ('illegalaccess',),
    'ide_inaccessible_module': ('inaccessibleobjectexception',),
    'ide_unsatisfied_dependency': ('requires plugin',),
    'ide_initialization_failed': ('initialization failed',),
    'ide_project_opened': ('project opened',),
    'ide_project_open_error': ('project', 'cannot open'),
    'ide_agreement_reference': ('agreement',),
    'ide_import_config_reference': ('import', 'config'),
    'ide_startup_wizard_reference': ('startupwizard',),
    'plugin_list_with_ktav': ('loaded custom plugins', 'ktav'),
    'ktav_plugin_error': ('plugin', 'ktav', 'error'),
    'ktav_incompatibility': ('incompatible', 'ktav'),
    'license_dialog_reference': ('license', 'dialog'),
    'first_run_dialog_reference': ('first', 'dialog'),
    'project_trust_reference': ('trust', 'project'),
    'ktav_startup_activity': ('[ktav startup] project opened:',),
    'ktav_project_service': ('[ktav lsp] ktavlspprojectservice created',),
    'ktav_discovery_entered': ('[ktav discovery] starting binary resolution',),
    'fixture_name_reference': (FIXTURE_SOURCE.name.lower(),),
}


def _log_inventory(log_path, expected_bundled, fixture_uri):
    """Summarize the final log snapshot as integer counters (no payloads).

    Reads the whole log and counts fixed marker hits. Never prints or
    returns log lines, paths, URIs, or exception details. On a read
    failure returns ``log_readable: False`` with all counters at zero,
    so the timeout report still occurs without leaking anything.

    Absence and unreadability are distinguished explicitly:

      * ``log_status`` is one fixed enumerated string — ``'missing'``,
        ``'unreadable'``, or ``'readable'`` — never an exception or path;
      * ``log_status == 'missing'`` requires a ``FileNotFoundError`` from
        ``stat()``: only that proves the log does not exist;
      * any OTHER ``OSError`` from ``stat()`` (e.g. a permission error on
        a parent directory) cannot prove either existence or absence, so
        ``log_stat_failed`` is set and ``log_status`` is ``'unreadable'``
        — reported as unreadable rather than silently misreported as
        missing (``Path.is_file()`` returns ``False`` for such errors on
        all supported Python versions, which is exactly why ``is_file()``
        is not used as the existence probe here);
      * an ``OSError`` from ``read_text()`` on an existing file yields
        ``log_file_present: True`` with ``log_status: 'unreadable'``.
    """
    inventory = {
        'log_file_present': False,
        'log_stat_failed': False,
        'log_readable': False,
        'log_status': 'missing',
        'log_lines': 0,
        'discovery_marker_count': 0,
        'resolved_command_marker_count': 0,
        'starting_process_marker_count': 0,
        'process_started_marker_count': 0,
        'initialize_marker_count': 0,
        'diagnostics_received_marker_count': 0,
        'matching_fixture_diagnostics_count': 0,
        'path_fallback_count': 0,
        'client_id_count': 0,
    }
    inventory.update(dict.fromkeys(_EARLY_MARKERS, 0))
    try:
        log_path.stat()
    except FileNotFoundError:
        # The ONLY outcome that proves absence.
        return inventory
    except OSError:
        # Cannot prove absence (e.g. permission error on a parent dir):
        # report unreadable, never silently as missing.
        inventory['log_stat_failed'] = True
        inventory['log_status'] = 'unreadable'
        return inventory
    inventory['log_file_present'] = True
    try:
        lines = log_path.read_text(encoding='utf-8', errors='replace').splitlines()
    except OSError:
        inventory['log_status'] = 'unreadable'
        return inventory
    inventory['log_status'] = 'readable'
    inventory['log_readable'] = True
    inventory['log_lines'] = len(lines)
    for line in lines:
        lower = line.lower()
        for key, tokens in _EARLY_MARKERS.items():
            if all(token in lower for token in tokens):
                inventory[key] += 1
        if FALLBACK_MARKER in line:
            inventory['path_fallback_count'] += 1
        if DISCOVERY_PREFIX in line:
            inventory['discovery_marker_count'] += 1
        if RESOLVED_PREFIX in line:
            inventory['resolved_command_marker_count'] += 1
        if START_PREFIX in line:
            inventory['starting_process_marker_count'] += 1
        if PROCESS_STARTED_RE.search(line):
            inventory['process_started_marker_count'] += 1
        if INIT_MARKER in line:
            inventory['initialize_marker_count'] += 1
        inventory['client_id_count'] += len(CLIENT_ID_RE.findall(line))
        if '[Ktav LSP Client] publishDiagnostics received:' in line:
            inventory['diagnostics_received_marker_count'] += 1
        if DIAG_LINE_RE.search(line):
            diag, _ = parse_diagnostics_line(line, fixture_uri)
            if diag is not None:
                inventory['matching_fixture_diagnostics_count'] += 1
    # Only qualified Java symbols. Never emit exception messages, stack
    # source locations, fixture text, or arbitrary tokens from the log.
    symbol = r'(?:java|javax|jdk|sun|com\.intellij|org\.jetbrains|lang\.ktav)(?:\.[A-Za-z_$][A-Za-z0-9_$]*)+'
    causes = set()
    frames = []
    for line in lines:
        match = re.search(r'(?<![\w.$])(' + symbol + r'(?:Exception|Error))(?=[:\s]|$)', line)
        if match and len(match[1]) <= 160 and len(causes) < 8:
            causes.add(match[1])
        frame = re.match(r'^\s*at\s+(?:[\w.]+/)?(' + symbol + r')\(', line)
        if frame and len(frame[1]) <= 160 and len(frames) < 8 and frame[1] not in frames:
            frames.append(frame[1])
    inventory['exception_types'] = sorted(causes)
    inventory['stack_symbols'] = frames
    return inventory


def _report_timeout(log_path, expected_bundled, fixture_uri=None,
                    x11_inventory_path=None, x11_request_path=None):
    """Fail with structured evidence without claiming a root cause.

    Prints fixed log markers plus an optional timeout-only X11 category/count
    snapshot. Neither inventory establishes causality or counts as smoke
    success. Runs BEFORE main()'s temp cleanup.
    """
    if x11_inventory_path is not None and x11_request_path is not None:
        x11 = _request_x11_observation(x11_inventory_path, x11_request_path)
    else:
        x11 = _empty_x11_inventory('query_failed')
    inventory = _log_inventory(log_path, expected_bundled, fixture_uri)
    print('intellij zip smoke: timed out waiting for bundled-LSP diagnostic round trip')
    print('  evidence inventory (fixed names and integer counts from the final log snapshot):')
    for key in (
        'log_file_present',
        'log_readable',
        'log_status',
        *_EARLY_MARKERS,
        'log_lines',
        'discovery_marker_count',
        'resolved_command_marker_count',
        'starting_process_marker_count',
        'process_started_marker_count',
        'initialize_marker_count',
        'diagnostics_received_marker_count',
        'matching_fixture_diagnostics_count',
        'path_fallback_count',
        'client_id_count',
    ):
        print(f'    {key}: {inventory[key]}')
    for key in ('exception_types', 'stack_symbols'):
        print(f"    {key}: {', '.join(inventory.get(key, [])) or 'none'}")
    print('  optional X11 observation (timeout-only, diagnostic; not causal or smoke evidence):')
    for key in (
        'status', 'root_window_count', 'inspected_window_count',
        'visible_window_count', 'focused_window_count',
        'focused_visible_window_count',
    ):
        print(f'    x11_{key}: {x11[key]}')
    for category in _X11_CATEGORIES:
        counts = x11['categories'][category]
        print(f'    x11_{category}_visible_count: {counts["visible_count"]}')
        print(f'    x11_{category}_focused_count: {counts["focused_count"]}')
    raise SystemExit(
        'intellij zip smoke: timed out waiting for bundled-LSP diagnostic '
        'round trip (see evidence inventory above)'
    )


def launch_and_verify(ide_dir, plugins_dir, project_dir, log_path, expected_bundled, fixture_uri):
    # ONE temp root shared with main(): derived from log_path, so the file
    # polled below and the -Didea.log.path the IDE writes to can never
    # disagree. main() owns the root's lifecycle; nothing is removed here.
    temp = log_path.parent.parent
    # Override IDE directories through launcher properties, not a replacement
    # VM options file: the installed product owns its runtime defaults.
    properties = temp / 'smoke.properties'
    properties.write_text('\n'.join([
        f'idea.config.path={temp / "config"}',
        f'idea.system.path={temp / "system"}',
        f'idea.log.path={log_path.parent}',
        f'idea.plugins.path={plugins_dir}',
        'idea.exclude.plugins=com.intellij.modules.cidr.lang',
    ]) + '\n', encoding='utf-8')
    environment = dict(os.environ)
    environment.pop('IDEA_VM_OPTIONS', None)
    environment['IDEA_PROPERTIES'] = str(properties)
    environment['PATH'] = os.pathsep.join(
        entry for entry in environment.get('PATH', '').split(os.pathsep)
        if not (Path(entry) / 'ktav-lsp').exists()
    )
    if shutil.which('ktav-lsp', path=environment['PATH']) is not None:
        die('ambient ktav-lsp on PATH would mask failed bundled discovery')
    # Besides the PATH filter above, drop any ambient override variables:
    environment.pop('KTAV_LSP_PATH', None)
    environment.pop('NODE_PATH', None)
    # The IDE under test must never see the Marketplace publish token that
    # the release job exports; strip it before spawning the subprocess.
    environment.pop('INTELLIJ_PUBLISH_TOKEN', None)
    # The IntelliJ launcher accepts a project directory followed by file
    # paths to open in that project. Passing the fixture alone (or not at
    # all) would open only the project view, which never triggers a
    # language-server round trip; opening the file explicitly is what makes
    # the plugin attach and produce publishDiagnostics.
    x11_inventory_path = temp / 'x11-inventory.json'
    x11_request_path = temp / 'x11-observe'
    process = subprocess.Popen(
        [
            'xvfb-run', '-a', sys.executable, str(Path(__file__).resolve()),
            '_x11-launch', str(x11_inventory_path), str(x11_request_path),
            str(ide_dir / 'bin/idea.sh'), str(project_dir),
            str(project_dir / FIXTURE_SOURCE.name),
        ],
        env=environment, start_new_session=True,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    deadline = time.monotonic() + START_TIMEOUT
    try:
        while time.monotonic() < deadline:
            if process.poll() is not None:
                die(f'IDE exited early with code {process.returncode}')
            try:
                text = log_path.read_text(encoding='utf-8', errors='replace')
            except OSError:
                text = None
            if text is not None:
                lines = text.splitlines()
                # One ordered pass over the log correlates the six records
                # by session id (see find_session_triple). None here simply
                # means no complete chain exists in the whole snapshot; the
                # (fallback, wrong path/command, missing ids) die
                # immediately inside.
                triple = find_session_triple(lines, expected_bundled, fixture_uri)
                if triple is not None:
                    return triple
            time.sleep(2)
        _report_timeout(
            log_path, expected_bundled, fixture_uri,
            x11_inventory_path, x11_request_path,
        )
    finally:
        # Terminate the whole process group regardless of the leader's state:
        # xvfb-run may have already exited while IDEA descendants (same group,
        # thanks to start_new_session=True) are still running.
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass  # nothing left in the group
        # Grace period for the group (not just the leader) to exit.
        for _ in range(10):
            try:
                os.killpg(process.pid, 0)
            except ProcessLookupError:
                break
            time.sleep(1)
        else:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        try:
            process.wait(timeout=30)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=30)
        # temp is main()'s shared root; it is cleaned up in main()'s finally.


def main():
    if len(sys.argv) != 2:
        raise SystemExit('usage: check_intellij_zip_smoke.py PLUGIN_ZIP')
    plugin_zip = Path(sys.argv[1]).resolve()
    if not plugin_zip.is_file():
        die(f'plugin zip not found: {plugin_zip}')
    root = Path(__file__).resolve().parents[1]  # repository root, independent of cwd
    fixture = root / FIXTURE_SOURCE
    if not fixture.is_file():
        die(f'fixture not found: {fixture}')
    # Fail closed BEFORE any execution: no trusted IDE, no smoke.
    ide_dir = resolve_trusted_ide()

    temp = Path(tempfile.mkdtemp(prefix='ktav-idea-smoke-ide-'))
    try:
        # A clean, plugin-only directory under the SAME temp root as the log:
        # an IDEA distribution may already ship plugins/, so mkdir()-ing
        # inside ide_dir can raise FileExistsError, and mixing bundled
        # plugins with the candidate is unnecessary. -Didea.plugins.path
        # below points exactly here.
        plugins_dir = temp / 'installed-plugins'
        plugins_dir.mkdir()
        plugin_root, plugin_jar = extract_zip(plugin_zip, temp / 'plugin')
        # Install the extracted plugin root exactly where the IDE looks via
        # -Didea.plugins.path ("Install Plugin from Disk" equivalent).
        installed = plugins_dir / plugin_root.name
        shutil.move(str(plugin_root), str(installed))
        if not (installed / 'lib/bin/linux-x64/ktav-lsp').is_file():
            die('installed plugin lacks the bundled LSP binary')
        # Re-check the SAME JAR whose descriptor was validated during
        # extraction (the descriptor lives inside the plugin JAR, not at
        # the plugin-root top level).
        if not (installed / plugin_jar).is_file():
            die(f'installed plugin lacks the plugin JAR {plugin_jar}')
        # The exact binary that discovery must report: the one unpacked from
        # the FINAL zip and installed, fully resolved (symlink-free).
        expected_bundled = (installed / 'lib/bin/linux-x64/ktav-lsp').resolve()

        project_dir = temp / 'project'
        project_dir.mkdir()
        # Open an existing directory-based IDEA project, not a folder that
        # first needs interactive project creation or import.
        idea = project_dir / '.idea'
        idea.mkdir()
        (idea / 'misc.xml').write_text('<project version="4"/>', encoding='utf-8')
        (idea / 'modules.xml').write_text(
            '<project version="4"><component name="ProjectModuleManager"><modules>'
            '<module fileurl="file://$PROJECT_DIR$/fixture.iml" filepath="$PROJECT_DIR$/fixture.iml"/>'
            '</modules></component></project>', encoding='utf-8')
        (project_dir / 'fixture.iml').write_text(
            '<module type="EMPTY_MODULE" version="4"><component name="NewModuleRootManager">'
            '<content url="file://$MODULE_DIR$"/><orderEntry type="sourceFolder" forTests="false"/>'
            '</component></module>', encoding='utf-8')
        shutil.copyfile(fixture, project_dir / fixture.name)
        # The IDE opens the copied file inside project_dir (see launch args),
        # so diagnostics must be matched against THAT file's URI, not the
        # source fixture in the checkout.
        project_fixture = project_dir / fixture.name
        fixture_uri = project_fixture.resolve().as_uri()
        log_dir = temp / 'log'
        log_path = log_dir / 'idea.log'  # matches -Didea.log.path in launch_and_verify
        evidence = launch_and_verify(
            ide_dir, plugins_dir, project_dir, log_path, expected_bundled, fixture_uri
        )
        print('IntelliJ ZIP consumer smoke OK: bundled ktav-lsp served BadEscapeSequence diagnostics')
        discovery_line, resolved_line, starting_line, started_line, init_line, diag = evidence
        print('  evidence: discovery reported the binary installed from the plugin zip, client', _client_id(discovery_line))
        print('  evidence: resolved server command equals the same bundled path and client id, client', _client_id(resolved_line))
        # Never print the command itself twice over; the client id only.
        print('  evidence: process launch requested via the same exact bundled path, client', _client_id(starting_line))
        # Never print the PID beyond proof of existence; the client id only.
        print('  evidence: ProcessBuilder start succeeded (PID record after Starting process), client', _client_id(started_line))
        print('  evidence:', init_line.strip()[:200])
        # Never print the full JSON (it embeds the private temp fixture URI);
        # only the diagnostic name is proven here.
        print(
            '  evidence: publishDiagnostics matched fixture URI with '
            f"diagnostic message: {str(diag.get('message', ''))[:120]}"
        )
    finally:
        shutil.rmtree(temp, ignore_errors=True)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '_x11-launch':
        if len(sys.argv) < 6:
            raise SystemExit(2)
        raise SystemExit(_x11_launch(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4:]))
    if len(sys.argv) > 1 and sys.argv[1] == '_x11-probe':
        if len(sys.argv) != 4:
            raise SystemExit(2)
        _x11_probe(Path(sys.argv[2]), Path(sys.argv[3]))
        raise SystemExit(0)
    main()
