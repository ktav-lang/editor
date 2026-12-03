>>>>> lang=en
Add the following to `~/.config/helix/languages.toml`:

```toml
[[language]]
name = "ktav"
scope = "source.ktav"
file-types = ["ktav"]
roots = [".git"]
comment-token = "##"
indent = { tab-width = 2, unit = "  " }
language-servers = ["ktav-lsp"]

[language-server.ktav-lsp]
command = "ktav-lsp"
```

Install the language server (Rust 1.88+; ktav-lsp 0.9.0 is a source-bound,
unpublished release candidate, so build from this repository):

```sh
cargo install --path lsp --locked
```

Verify with `:lsp-restart` after opening a `.ktav` file. Diagnostics
appear inline; hover with `K` (default keymap).

Stock Helix does not support LSP semantic-token highlighting. This
configuration enables LSP features such as diagnostics and hover, not
syntax colouring. Highlighting requires a separately implemented Ktav
tree-sitter grammar and highlight queries; this repository does not
provide them. `grammars/ktav.tmLanguage.json` is a TextMate grammar,
not a tree-sitter grammar, and cannot be installed as one.
See [Helix language configuration](https://docs.helix-editor.com/languages.html#tree-sitter-grammar-configuration).
>>>>> lang=ru
Добавьте в `~/.config/helix/languages.toml`:

```toml
[[language]]
name = "ktav"
scope = "source.ktav"
file-types = ["ktav"]
roots = [".git"]
comment-token = "##"
indent = { tab-width = 2, unit = "  " }
language-servers = ["ktav-lsp"]

[language-server.ktav-lsp]
command = "ktav-lsp"
```

Установите language server (нужен Rust 1.88+; ktav-lsp 0.9.0 — source-bound,
неопубликованный release candidate, собирайте из этого репозитория):

```sh
cargo install --path lsp --locked
```

Проверьте `:lsp-restart` после открытия файла `.ktav`. Диагностика
отображается инлайново; hover — `K` (клавиша по умолчанию).

Стандартный Helix не поддерживает подсветку semantic tokens от LSP.
Эта настройка включает LSP-функции, например диагностику и hover,
но не подсветку синтаксиса. Для неё нужны отдельно реализованные
tree-sitter-грамматика Ktav и запросы подсветки; в этом репозитории их
нет. `grammars/ktav.tmLanguage.json` — грамматика TextMate, а не
tree-sitter, и установить её как tree-sitter-грамматику нельзя.
См. [настройку языков Helix](https://docs.helix-editor.com/languages.html#tree-sitter-grammar-configuration).
>>>>> lang=zh
添加以下内容到 `~/.config/helix/languages.toml`:

```toml
[[language]]
name = "ktav"
scope = "source.ktav"
file-types = ["ktav"]
roots = [".git"]
comment-token = "##"
indent = { tab-width = 2, unit = "  " }
language-servers = ["ktav-lsp"]

[language-server.ktav-lsp]
command = "ktav-lsp"
```

安装 language server（需要 Rust 1.88+；ktav-lsp 0.9.0 是 source-bound 的未发布 release candidate，请从本仓库构建）：

```sh
cargo install --path lsp --locked
```

打开 `.ktav` 文件后用 `:lsp-restart` 验证。诊断信息内联显示;
悬停(默认按键 `K`)可查看提示。

标准 Helix 不支持 LSP 语义令牌高亮。此配置启用诊断、悬停等
LSP 功能,不会启用语法高亮。高亮需要另行实现 Ktav tree-sitter
语法和高亮查询;本仓库不提供这些文件。
`grammars/ktav.tmLanguage.json` 是 TextMate 语法,不是
tree-sitter 语法,不能按后者安装。
参见 [Helix 语言配置](https://docs.helix-editor.com/languages.html#tree-sitter-grammar-configuration)。
