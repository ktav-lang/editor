# Changelog — `ktav-lsp`

All notable changes to the `ktav-lsp` crate are documented here. The
format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
this crate adheres to [Semantic Versioning](https://semver.org/) with
the Cargo convention that a minor bump is breaking while pre-1.0.

**Languages:** **English** · [Русский](docs/CHANGELOG.ru.md) · [简体中文](docs/CHANGELOG.zh.md)

## [0.8.1] — 2026-10-26

Pin `ktav = "=0.8.1"` and spec `v0.8.1`; update the conformance inventory
from 319 to 340 fixtures. Explicit roots left open at EOF now produce
an LSP error; regression tests pin opener-to-EOF ranges for LF, CRLF and
lone CR. Uppercase base prefixes remain Strings. No 0.9 API is included.

## [0.9.0] — 2026-12-22

The LSP now uses `ktav` 0.9.* from crates.io, locked to 0.9.0.
The conformance suite uses `spec/versions/0.9/tests` (240 valid,
165 invalid, 5 unrepresentable, 4 parseable-unrepresentable,
13 strict-lossy fixtures).

- The formatter rejoins inline objects and arrays that were wrapped onto
  several lines, and collapses empty multiline strings to `()` / `(())`.
  It changes only whitespace and line breaks, and only when the result parses.

## [0.8.0] — 2026-09-30

All three components (`ktav-lsp`, the VS Code extension, the IntelliJ
plugin) move to 0.8.0 in step with the `ktav` crate and the
specification — see the root [`CHANGELOG.md`](../CHANGELOG.md)
(0.8.0 section) for the full list.

- Source builds require Rust 1.88 for the locked dependency graph;
  CI builds all targets on that declared minimum as well as stable.
- Completion keeps separator whitespace and raw marker placement valid,
  including UTF-8/UTF-16 positions, BOM and LF/CR/CRLF. Pair suggestions do
  not rewrite Array strings, multiline bodies or existing values.
- Document symbol declaration ranges contain their values, nested children and
  compound/multiline closers. Separate selections retain exact first-source
  navigation anchors, including reopened dotted prefixes and array items.
- Exact § 3.6 / § 5.2 scalar classification (`01234`, `0_7`, `1_`,
  `2026-09-28` are Strings) and the exact § 3.3 whitespace set.
- Inline compounds: `::` values stay raw Strings; quoted key segments
  are opaque.
- Hover no longer crashes on long non-ASCII strings and resolves nested,
  quoted and escaped keys.
- The spec conformance test covers every corpus category and fails
  without the submodule.
- Semantic tokens: multi-line string blocks (`(` / `((`) no longer leak
  ordinary line-shape rules onto their content lines, and an inline key
  escaping a structural byte after a comma no longer desyncs the
  scanner. A new corpus-wide test guards both.
- LF, CR and CRLF documents behave the same in every handler; the
  formatter no longer treats a single `#` as a comment or `key:: ((` as a
  block opener; a leading BOM is ignored; symbols get ranges for inline
  keys. Corpus tests now also cover symbols, hover, tokens and
  formatting — see the root [`CHANGELOG.md`](../CHANGELOG.md).
- Semantic tokens: a quoted key segment covers only its content and
  carries the new `quoted` modifier, so editors colour the quotes
  separately.

## [0.5.0] — 2026-05-27

Sync to `ktav 0.5.0` and spec `0.5.0`.

### Changed

- `Cargo.toml`: `ktav = "0.5.0"` (was `"0.3.1"`).
- License: dual `MIT OR Apache-2.0` (was MIT-only).
- `tokens`: comments now require `##`; single `#` is an ordinary character.
- `tokens`: typed markers `:i` and `:f` removed (spec 0.5.0 drop); type is
  inferred from the lexical form of the scalar.
- `tokens`: `looks_numeric` extended with hex (`0x`), octal (`0o`), binary
  (`0b`) prefixes and underscore separators (spec 0.5.0 number literals).
- `diagnostics`: removed legacy `InvalidTypedScalar` range heuristic.

## [0.3.1] — 2026-05-10

Sync to `ktav 0.3.1` and spec `0.1.1`. Adds top-level Array support
in the document-symbols outline.

### Changed

- `build_symbols` now recognises a top-level Array root (per spec
  § 5.0.1) and renders its items as `[0]`, `[1]`, … outline entries.
  Object roots are unchanged.
- `Cargo.toml`: `ktav = "0.3.1"` (was `"0.3.0"`).

### Tests

- New: `document_symbols_built_from_top_level_array_of_scalars`,
  `document_symbols_top_level_array_of_objects_have_children` (in
  `tests/integration.rs`).
- New: `top_level_array_of_scalars_preserved`,
  `top_level_array_of_objects_preserved` (in
  `tests/format_pipeline.rs`).
- Updated: pre-existing `MissingSeparatorSpace` / `EmptyKey` /
  Cyrillic byte-column fixtures use a leading anchor pair so the
  malformed-pair branch is still exercised under spec 0.1.1.

## [0.1.5] — 2026-05-01

Internal refactor of the diagnostic pipeline. No public API changes.

### Changed

- **Diagnostics** now consume `ktav::Error::Structured(ErrorKind)` from
  `ktav 0.1.5+`: the `Diagnostic.range` is built directly from the
  variant's byte-offset `Span` (via `Span::line_col`) instead of being
  re-derived by regex-matching the formatted error message and re-running
  the offending line through the shared line classifier. Range tightness
  is now driven by the parser's own knowledge of the failure point,
  yielding strictly equal-or-narrower ranges for every category — e.g.
  `MissingSeparatorSpace` for `key:value\n` now highlights bytes 4..9
  (the glued body `value`) rather than 3..9 (colon + body).
- Existing `tests/error_format_pinning.rs` accepts both `Error::Syntax(_)`
  and `Error::Structured(_)` and asserts on the rendered Display string —
  the contract is the message text, not the enum variant.
- `tests/integration.rs` range expectations tightened to the new
  structured spans (`MissingSeparatorSpace` 4..9, `InvalidTypedScalar`
  6..10 etc.). Cyrillic byte-column test re-pinned to the body span
  start (byte 7 for `имя:значение\n`).
- `tests/spec_conformance.rs` accepts the new `MissingSeparator` /
  `UnbalancedBracket` Display strings as aliases for the spec
  categories `OrphanLine` / `MismatchedBracket`.

### Added

- `tests/structured_diagnostics.rs` — per-variant assertions covering
  all 10 spec-defined `ErrorKind` variants plus a Cyrillic byte-column
  test that exercises `tokens::byte_to_utf16` on the diagnostic-range
  conversion path.

### Internal

- Regex-extraction code (`extract_line_number`, `extract_quoted_key`,
  per-category `range_for_*` helpers) is preserved as
  `compute_range_legacy`, reachable only via `Error::Syntax(_)`. The
  parser in `ktav 0.1.5+` no longer constructs that variant, but
  `ktav::Error` is `#[non_exhaustive]` and downstream wrappers may
  still surface it — the legacy path is kept as defence-in-depth.
- `ktav` dependency bumped from `0.1.4` to `0.1.5` (registry pin),
  picking up the structured-error API. Local sibling-checkout
  development can be restored via `.cargo/config.toml` patch (per-
  developer, not tracked) when iterating against an unpublished
  ktav.

### Breaking (internal)

- The crate version is bumped to **0.1.5**, so `ktav-lsp` 0.1.4-shaped
  callers (none external — this is a leaf binary) recompile cleanly
  against `ktav 0.1.5+`.

## [0.1.0] — 2026-04-26

Initial release.

### Added

- Single-binary LSP server (`ktav-lsp`) over stdin/stdout, built on
  `tower-lsp` 0.20 and `tokio`.
- **Diagnostics** — re-parses on `did_open` / `did_change` / `did_save`,
  publishes `ktav::Error::Syntax` messages on the offending line. Line
  numbers are recovered from the message via two regexes that cover all
  shapes emitted by `ktav` 0.1.4 (`Line N: …`, `Invalid key at line N: …`,
  `Empty key at line N`).
- **Hover** — for `key: …` lines, looks the dotted path up in the parsed
  tree and reports the inferred type and value.
- **Completion** — context-aware after a `:` separator: offers `null`,
  `true`, `false`, openers (`{`, `[`, `(`, `((`), empty literals (`{}`,
  `[]`, `()`), the raw marker (`:`), and typed-scalar markers (`i`, `f`).
- **Document symbols** — outline tree from `Value::Object`; scalars map
  to Property/Number/String, objects to Module, arrays to Array.
- **Semantic tokens (full)** — six token types: `comment`, `keyword`,
  `number`, `string`, `property`, `operator`. Index ordering is part of
  the public legend.
- Logging via `tracing` to stderr; `KTAV_LSP_LOG` env var controls level.
- Integration and unit tests covering the diagnostic regexes, semantic
  token legend, and document-symbol tree shape.
