>>>>> lang=en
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

>>>>> lang=ru
### Neovim

С [`nvim-lspconfig`](https://github.com/neovim/nvim-lspconfig):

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

Затем соберите и установите из этого репозитория (ktav-lsp 0.9.0 —
source-bound, неопубликованный release candidate): `cargo install --path lsp --locked`.

>>>>> lang=zh
### Neovim

借助 [`nvim-lspconfig`](https://github.com/neovim/nvim-lspconfig):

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

然后从本仓库构建并安装（ktav-lsp 0.9.0 是 source-bound 的未发布 release candidate）：`cargo install --path lsp --locked`。

