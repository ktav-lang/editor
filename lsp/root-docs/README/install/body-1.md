>>>>> lang=en
## Install

Source builds require Rust 1.88+ for the current locked dependency graph.
CI builds all targets on the declared minimum as well as running the
existing stable-toolchain checks. Unlocked installs may need newer Rust
if transitive dependencies raise their requirements.

```bash
cargo install ktav-lsp
```

This drops a `ktav-lsp` binary into `~/.cargo/bin/`. No configuration file
required.

The unpublished `ktav-lsp` 0.9.0 candidate uses `ktav` 0.9.* from crates.io.
Build from the `lsp` directory to use the locked core version 0.9.0:

```bash
cargo install --path . --locked
```

>>>>> lang=ru
## Установка

Для сборки исходников с текущим закреплённым графом зависимостей нужен
Rust 1.88+. CI собирает все targets на объявленном минимуме и сохраняет
проверки stable-toolchain. Установка без `--locked` может потребовать
более новый Rust при повышении требований транзитивных зависимостей.

```bash
cargo install ktav-lsp
```

Это положит бинарь `ktav-lsp` в `~/.cargo/bin/`. Конфигурационный файл
не требуется.

Кандидат `ktav-lsp` 0.9.0 ещё не опубликован. Он использует `ktav` 0.9.* из crates.io.
Для сборки с закреплённым ядром 0.9.0 выполните из каталога `lsp`:

```bash
cargo install --path . --locked
```

>>>>> lang=zh
## 安装

当前锁定依赖图的源码构建需要 Rust 1.88+。CI 在声明的最低版本上
构建所有 targets,同时保留原有 stable 工具链检查。若传递依赖提高
要求,不带 `--locked` 的安装可能需要更新的 Rust。

```bash
cargo install ktav-lsp
```

这会将 `ktav-lsp` 二进制安装到 `~/.cargo/bin/`。无需配置文件。

尚未发布的 `ktav-lsp` 0.9.0 候选版使用 crates.io 上的 `ktav` 0.9.*。
在 `lsp` 目录中运行以下命令，使用锁定的核心版本 0.9.0：

```bash
cargo install --path . --locked
```

