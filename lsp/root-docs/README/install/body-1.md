>>>>> lang=en
## Install

Source builds require Rust 1.88+ for the current locked dependency graph.
CI builds all targets on the declared minimum as well as running the
existing stable-toolchain checks. Unlocked installs may need newer Rust
if transitive dependencies raise their requirements.

```bash
cargo install ktav-lsp --locked
```

This drops a `ktav-lsp` binary into `~/.cargo/bin/`. No configuration file
required.

To build from a checkout, run in the `lsp` directory:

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
cargo install ktav-lsp --locked
```

Это положит бинарь `ktav-lsp` в `~/.cargo/bin/`. Конфигурационный файл
не требуется.

Для сборки из локальной копии выполните в каталоге `lsp`:

```bash
cargo install --path . --locked
```

>>>>> lang=zh
## 安装

当前锁定依赖图的源码构建需要 Rust 1.88+。CI 在声明的最低版本上
构建所有 targets,同时保留原有 stable 工具链检查。若传递依赖提高
要求,不带 `--locked` 的安装可能需要更新的 Rust。

```bash
cargo install ktav-lsp --locked
```

这会将 `ktav-lsp` 二进制安装到 `~/.cargo/bin/`。无需配置文件。

从源码构建时，请在 `lsp` 目录中运行：

```bash
cargo install --path . --locked
```

