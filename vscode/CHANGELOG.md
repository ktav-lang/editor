# Changelog

**Languages:** **English** · [Русский](docs/CHANGELOG.ru.md) · [简体中文](docs/CHANGELOG.zh.md)

## [0.8.1] — 2026-10-26

Align with `ktav-lsp` 0.8.1. TextMate corpus coverage grows to all 228
valid spec 0.8.1 fixtures; explicit vectors keep `0O17`, `0B101` and
signed uppercase prefixes as Strings in pair, array and inline contexts.
LSP diagnostics inherit the explicit-root EOF fix. Update EN/RU/ZH docs.

## [0.9.0] — Unreleased (release candidate)

Align with `ktav-lsp` 0.9.0 (source-bound, unpublished). Corpus coverage
targets the spec 0.9 tests tree. No marketplace or registry publication.

## [0.8.0] — 2026-09-30

All three components (`ktav-lsp`, the VS Code extension, the IntelliJ
plugin) move to 0.8.0 in step with the `ktav` crate and the
specification — see the root [`CHANGELOG.md`](../CHANGELOG.md)
(0.8.0 section) for the full list.

- TextMate grammar: exact § 3.6 / § 5.2 number scopes, surrogate-pair
  aware `\uXXXX`, raw `::` values and quoted keys inside inline objects,
  and a fix for classification that failed off column 0.
- A real tokenizer test (`npm run test:unit`) now runs the grammar
  over the vectors.
- The packaged extension now includes its production dependencies
  (`vscode-languageclient`); the 0.6.1 VSIX was built without them.
- TextMate grammar: a top-level single-line inline object or array is
  highlighted; a corpus-wide tokenizer test covers every valid fixture.
- TextMate keeps implicit root Array context after scalar items and nested
  compounds. Legal hash/multiword keys and positional quotes retain exact
  key/value spans, covered by stateful tokenizer regressions.
- Works in Restricted Mode (`ktav.server.path` from an untrusted
  workspace is ignored), and Ktav files no longer box non-ASCII text
  such as Cyrillic keys or `§`, including a tab restored at window start.
- New default palette: green keys with a soft underline (theme colour
  `ktav.keyUnderline`), bold quoted-key content between magenta quotes,
  gray `##` comments; the paired quote of a quoted key is highlighted
  like a matching bracket.

## 0.5.0

- Bundles `ktav-lsp 0.5.0` (sync to ktav 0.5.0 + spec 0.5.0).
- TextMate grammar: comment pattern updated to `##` (spec 0.5.0).
- TextMate grammar: removed `:i`/`:f` typed-marker patterns.
- TextMate grammar: added inline-compound patterns (`{key: val, …}`,
  `[v1, v2, …]`), escape sequences, and hex/oct/bin number literals.
- License: dual `MIT OR Apache-2.0`.

## 0.3.1

- Bundles `ktav-lsp 0.3.1` (sync to ktav 0.3.1 + spec 0.1.1).
- Document-symbols outline now lists top-level Array items as
  `[0]`, `[1]`, … entries.

## 0.1.0

Initial release.

- Syntax highlighting for `.ktav` files via shared TextMate grammar
- Bracket matching for `{}` `[]` `()`
- Comment toggle (`#`)
- Auto-indent inside compounds
