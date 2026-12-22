>>>>> lang=en
## [0.9.0] — 2026-12-22

- `ktav-lsp` uses `ktav` 0.9.* from crates.io, locked to 0.9.0.
  The spec submodule pins `e946fa0a` (tests tree `a6dd5b4c`).
- Conformance corpus moves to the spec 0.9 tests tree: 240 valid,
  165 invalid (new `diagnostics09` and raw-byte UTF-8 vectors),
  5 unrepresentable, 4 parseable-unrepresentable, 13 strict-lossy.
- The formatter rejoins inline objects and arrays that were wrapped onto
  several lines, and collapses empty multiline strings to `()` / `(())`.
  It changes only whitespace and line breaks, and only when the result parses.
- `ktav-lsp` is on crates.io: `cargo install ktav-lsp --locked`. The VS Code
  and JetBrains plugins are attached to the GitHub Release.
- Historical 0.8.1 evidence (regression suites, license reviews,
  changelog snapshots) is preserved untouched.

>>>>> lang=ru
## [0.9.0] — 2026-12-22

- `ktav-lsp` использует `ktav` 0.9.* из crates.io с закреплённой версией 0.9.0.
  Подмодуль spec закреплён на `e946fa0a` (дерево тестов `a6dd5b4c`).
- Конформанс-corpus переведён на дерево тестов spec 0.9: 240 valid,
  165 invalid (новые `diagnostics09` и raw-byte UTF-8 векторы),
  5 unrepresentable, 4 parseable-unrepresentable, 13 strict-lossy.
- Форматтер собирает inline-объекты и массивы, разорванные на несколько строк,
  и сворачивает пустые многострочные строки в `()` / `(())`. Меняются только
  пробелы и переводы строк и только если результат корректно разбирается.
- `ktav-lsp` доступен на crates.io: `cargo install ktav-lsp --locked`. Плагины
  VS Code и JetBrains приложены к GitHub Release.
- Исторические доказательства 0.8.1 (регрессии, лицензионные обзоры,
  снапшоты changelog) сохранены без изменений.

>>>>> lang=zh
## [0.9.0] — 2026-12-22

- `ktav-lsp` 使用 crates.io 上的 `ktav` 0.9.*，锁定版本为 0.9.0。
  spec 子模块固定到 `e946fa0a`（测试树 `a6dd5b4c`）。
- 一致性语料切换到 spec 0.9 测试树：240 valid、165 invalid（新增
  `diagnostics09` 与 raw-byte UTF-8 向量）、5 unrepresentable、
  4 parseable-unrepresentable、13 strict-lossy。
- 格式化器会重新合并被拆成多行的行内对象和数组，并将空多行字符串折叠为
  `()` / `(())`。只更改空白和换行，且仅在结果可正确解析时生效。
- `ktav-lsp` 已发布到 crates.io：`cargo install ktav-lsp --locked`。VS Code
  和 JetBrains 插件附在 GitHub Release 中。
- 0.8.1 的历史证据（回归测试、许可证评审、changelog 快照）保持不变。

