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

Then install the server: `cargo install ktav-lsp --locked`.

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

Затем установите сервер: `cargo install ktav-lsp --locked`.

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

然后安装服务器：`cargo install ktav-lsp --locked`。

