>>>>> lang=en
## [0.9.0] — Unreleased (release candidate)

- `ktav-lsp` uses `ktav` 0.9.* from crates.io, locked to 0.9.0.
  The spec submodule pins `e946fa0a` (tests tree `a6dd5b4c`).
- Conformance corpus moves to the spec 0.9 tests tree: 240 valid,
  165 invalid (new `diagnostics09` and raw-byte UTF-8 vectors),
  5 unrepresentable, 4 parseable-unrepresentable, 13 strict-lossy.
- LSP, VS Code and IntelliJ 0.9.0 are unpublished candidates.
  Build the server with `cargo install --path lsp --locked`.
- Historical 0.8.1 evidence (regression suites, license reviews,
  changelog snapshots) is preserved untouched.

>>>>> lang=ru
## [0.9.0] — Не опубликован (release candidate)

- `ktav-lsp` использует `ktav` 0.9.* из crates.io с закреплённой версией 0.9.0.
  Подмодуль spec закреплён на `e946fa0a` (дерево тестов `a6dd5b4c`).
- Конформанс-corpus переведён на дерево тестов spec 0.9: 240 valid,
  165 invalid (новые `diagnostics09` и raw-byte UTF-8 векторы),
  5 unrepresentable, 4 parseable-unrepresentable, 13 strict-lossy.
- LSP, VS Code и IntelliJ 0.9.0 — неопубликованные кандидаты.
  Сборка сервера: `cargo install --path lsp --locked`.
- Исторические доказательства 0.8.1 (регрессии, лицензионные обзоры,
  снапшоты changelog) сохранены без изменений.

>>>>> lang=zh
## [0.9.0] — 未发布（release candidate）

- `ktav-lsp` 使用 crates.io 上的 `ktav` 0.9.*，锁定版本为 0.9.0。
  spec 子模块固定到 `e946fa0a`（测试树 `a6dd5b4c`）。
- 一致性语料切换到 spec 0.9 测试树：240 valid、165 invalid（新增
  `diagnostics09` 与 raw-byte UTF-8 向量）、5 unrepresentable、
  4 parseable-unrepresentable、13 strict-lossy。
- LSP、VS Code 和 IntelliJ 0.9.0 均为尚未发布的候选版。
  构建服务器：`cargo install --path lsp --locked`。
- 0.8.1 的历史证据（回归测试、许可证评审、changelog 快照）保持不变。

