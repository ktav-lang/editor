>>>>> lang=en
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

>>>>> lang=ru
### Helix

Добавьте в `~/.config/helix/languages.toml`:

```toml
[[language]]
name = "ktav"
file-types = ["ktav"]
language-servers = ["ktav-lsp"]

[language-server.ktav-lsp]
command = "ktav-lsp"
```

Затем соберите и установите из этого репозитория (ktav-lsp 0.9.0 —
source-bound, неопубликованный release candidate): `cargo install --path lsp --locked`.

>>>>> lang=zh
### Helix

在 `~/.config/helix/languages.toml` 中添加:

```toml
[[language]]
name = "ktav"
file-types = ["ktav"]
language-servers = ["ktav-lsp"]

[language-server.ktav-lsp]
command = "ktav-lsp"
```

然后从本仓库构建并安装（ktav-lsp 0.9.0 是 source-bound 的未发布 release candidate）：`cargo install --path lsp --locked`。

