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

ktav-lsp 0.9.0 is a source-bound, unpublished release candidate: the `ktav`
core is pinned to the git revision
`c1d569f60b7f64fe94b5f022082a52c0bcac194e` of `ktav-lang/rust`. Reproduce
the locked dependency graph by building from this repository:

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

ktav-lsp 0.9.0 — source-bound, неопубликованный release candidate: ядро `ktav`
закреплено за git-ревизией ktav-lang/rust (c1d569f60b7f64fe94b5f022082a52c0bcac194e).
Воспроизвести locked-граф зависимостей можно сборкой из исходников этого репозитория:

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

ktav-lsp 0.9.0 是 source-bound 的未发布 release candidate：核心 `ktav` 固定在
ktav-lang/rust 的 git 修订 c1d569f60b7f64fe94b5f022082a52c0bcac194e 上。
从本仓库源码构建即可复现 locked 依赖图：

```bash
cargo install --path . --locked
```

