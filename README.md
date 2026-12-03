# ktav-lang/editor

[![Release](https://img.shields.io/github/v/release/ktav-lang/editor?style=flat-square&sort=semver&label=release)](https://github.com/ktav-lang/editor/releases)
[![CI](https://img.shields.io/github/actions/workflow/status/ktav-lang/editor/ci.yml?style=flat-square&logo=github&label=CI)](https://github.com/ktav-lang/editor/actions)
![License: MIT OR Apache-2.0](https://img.shields.io/badge/license-MIT%20OR%20Apache--2.0-blue?style=flat-square)
[![Playground](https://img.shields.io/badge/playground-try%20online-7c3aed?style=flat-square&logo=rocket&logoColor=white)](https://ktav-lang.github.io/)

**Languages:** **English** · [Русский](docs/i18n/README.ru.md) · [简体中文](docs/i18n/README.zh.md)

**Playground:** convert JSON / YAML / TOML / INI ⇄ Ktav in your browser at **[ktav-lang.github.io](https://ktav-lang.github.io/)**.

> Editor support for the **[Ktav](https://github.com/ktav-lang/spec)** configuration format —
> syntax highlighting, IDE plugins, and a Language Server. One repo,
> four subprojects, one shared TextMate grammar.

## What's inside

| Subproject              | What it is                                                      | Install / publish to                                    |
|-------------------------|------------------------------------------------------------------|---------------------------------------------------------|
| [`grammars/`](grammars/)| Shared TextMate grammar + VS Code language configuration         | Reused by `vscode/` and `intellij/`                     |
| [`vscode/`](vscode/)    | Visual Studio Code extension                                     | VS Code Marketplace + Open VSX                          |
| [`intellij/`](intellij/)| IntelliJ Platform plugin (IntelliJ IDEA, RustRover, GoLand, …)   | JetBrains Marketplace                                   |
| [`lsp/`](lsp/)          | Language Server Protocol implementation (Rust, `tower-lsp`)      | crates.io as `ktav-lsp`                                 |
| [`docs/`](docs/)        | Editor-specific setup snippets (Helix, Neovim, Emacs, Sublime, Zed) | —                                                     |

## What you get as a Ktav user

LSP features depend on the editor's client. The IntelliJ plugin
integrates live diagnostics and whole-file formatting only; it does
not integrate hover, completion, document symbols or semantic tokens.
Its syntax highlighting is provided by a native lexer.

- **Syntax highlighting** — keys, scalars, the literal-string marker (`::`), multi-line strings, comments
- **Bracket matching & auto-close** — `{}` `[]` `()`
- **Comment toggle** — `Ctrl/Cmd+/` → `## comment`
- **Live diagnostics** (with the LSP) — every `MissingSeparatorSpace`, duplicate key, dotted-prefix conflict surfaces as a red squiggle on the offending line, with the same message the parser emits
- **Hover info** (with the LSP) — dotted path of the key under cursor, inferred type of the value
- **Completion** (with the LSP) — keywords (`null` / `true` / `false`), the literal-string marker (`::`), compound openers
- **Document symbols** (with the LSP) — outline reflecting the parsed `Value::Object` structure

## Architecture

```
                       ┌─────────────────────────────────────┐
                       │ ktav-lsp  (Rust binary, this repo)  │
                       │ • parses via the `ktav` crate       │
                       │ • diagnostics, hover, completion,   │
                       │   semantic tokens, document symbols │
                       └─────────────────────────────────────┘
                                          ▲
                                          │ LSP (JSON-RPC over stdio)
                 ┌────────────────────────┼───────────────────────┐
                 │                        │                       │
       ┌─────────┴────────┐   ┌───────────┴──────────┐   ┌────────┴───────┐
       │ VS Code          │   │ IntelliJ Platform    │   │ Helix / Neovim │
       │ ext (`vscode/`)  │   │ plugin (`intellij/`) │   │ + LSP config   │
       │                  │   │                      │   │                │
       │ TextMate grammar │   │ Native lexer         │   │ Highlighting:  │
       │ from grammars/   │   │ (no TextMate)        │   │ client-specific│
       │                  │   │                      │   │ (see below)    │
       └──────────────────┘   └──────────────────────┘   └────────────────┘
```

The TextMate grammar (VS Code) and the native IntelliJ lexer both give
instant cosmetic highlighting (no language server needed). The LSP
server offers *intelligent* features, but each editor's client decides
which are integrated. IntelliJ's built-in client provides live
diagnostics and whole-file formatting only; it does not integrate
hover, completion, document symbols or semantic tokens. Installing
`ktav-lsp` on PATH does not enable those missing client integrations.

Stock Helix uses tree-sitter for highlighting, not LSP semantic tokens;
this repo provides no Ktav tree-sitter grammar. The TextMate JSON cannot
serve as one. Neovim semantic highlighting depends on its LSP client
configuration. Zed additionally needs an extension registering the
Ktav language and server adapter; settings alone do not attach LSP
to Plain Text.

## Installing as a user

### VS Code

```
ext install ktav-lang.ktav
```

The extension auto-bundles the LSP server for the major platforms — no
extra install step.

### IntelliJ IDEA / RustRover / GoLand / etc.

Plugins → Marketplace → search **Ktav** → Install.

### Helix

Add to `~/.config/helix/languages.toml`:

```toml
[[language]]
name = "ktav"
file-types = ["ktav"]
language-servers = ["ktav-lsp"]

[language-server.ktav-lsp]
command = "ktav-lsp"
```

Then build and install from this repository (ktav-lsp 0.9.0 is a
source-bound, unpublished release candidate): `cargo install --path lsp --locked`.

### Neovim

With [`nvim-lspconfig`](https://github.com/neovim/nvim-lspconfig):

```lua
vim.filetype.add({ extension = { ktav = "ktav" } })
require("lspconfig.configs").ktav = {
  default_config = {
    cmd = { "ktav-lsp" },
    filetypes = { "ktav" },
    root_dir = require("lspconfig.util").root_pattern(".git"),
    settings = {},
  },
}
require("lspconfig").ktav.setup({})
```

Then build and install from this repository (ktav-lsp 0.9.0 is a
source-bound, unpublished release candidate): `cargo install --path lsp --locked`.

### Other editors

See [`docs/`](docs/) for Emacs (eglot), Sublime, and Zed.

## Hacking on this repo

Each subproject has its own toolchain. See its `README.md`:

- `grammars/` — pure JSON; no build
- `vscode/` — Node + `vsce`
- `intellij/` — JDK 17 + Gradle
- `lsp/` — Rust 1.88+ (minimum required by the locked dependency graph)

A single tag triggers a release of all four (see [`.github/workflows/release.yml`](.github/workflows/release.yml)).

## Versioning

Single semver across the monorepo: All four
subprojects publish under the same tag at the same time. The
CHANGELOG lists changes per subproject under each version heading.

## License

Ktav's own code is MIT OR Apache-2.0. See [LICENSE-MIT](LICENSE-MIT) and [LICENSE-APACHE](LICENSE-APACHE). Bundled third-party code retains its own licenses and notices; the first-party license does not replace them.

### Native binaries, notices and source

The license-checked release pipeline delivers each LSP executable together with `*.distribution.json`, readable `*.THIRD-PARTY-NOTICES.txt`, `*.NOTICE.json`, its compressed copy, the original Rust `*.COPYRIGHT-library.html`, `*.Cargo.lock`, and both Ktav license files. Platform-specific runtime notices are delivered alongside them. Keep the complete platform payload when redistributing; copying only the executable drops required materials.

The GNU Linux ARM64 payload also includes `ktav-lsp-source-aarch64-unknown-linux-gnu.tar.gz` and `*.source-binding.json`. Its retained startup code is subject to LGPL-2.1-or-later without the compiled-linking exception present in the reviewed x64 startup. The matching source archive supplies corresponding source and relinking materials; use its rebuild script to rebuild with modified startup source. This does not change the license of Ktav's own code.

Universal plugins carry the same complete payloads: `bin/<platform>/` in the VS Code extension and `lib/bin/<platform>/` in the IntelliJ plugin. The required ARM64 source archive adds approximately 94 MB to each universal plugin. CI verifies the actual VSIX/IntelliJ ZIP contents, executable notice resources and source bindings, not only staging directories. These checks do not retroactively replace historical published assets.

## Other Ktav implementations

- [`spec`](https://github.com/ktav-lang/spec) — specification + conformance suite
- [`rust`](https://github.com/ktav-lang/rust) — reference Rust crate (`cargo add ktav`)
- [`csharp`](https://github.com/ktav-lang/csharp) — C# / .NET (`dotnet add package Ktav`)
- [`golang`](https://github.com/ktav-lang/golang) — Go (`go get github.com/ktav-lang/golang`)
- [`java`](https://github.com/ktav-lang/java) — Java / JVM (`io.github.ktav-lang:ktav` on Maven Central)
- [`js`](https://github.com/ktav-lang/js) — JS / TS (`npm install @ktav-lang/ktav`)
- [`php`](https://github.com/ktav-lang/php) — PHP (`composer require ktav-lang/ktav`)
- [`python`](https://github.com/ktav-lang/python) — Python (`pip install ktav`)
