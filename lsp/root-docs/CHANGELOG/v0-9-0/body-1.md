>>>>> lang=en
## [0.9.0] — 2026-12-22

The LSP now uses `ktav` 0.9.* from crates.io, locked to 0.9.0.
The conformance suite uses `spec/versions/0.9/tests` (240 valid,
165 invalid, 5 unrepresentable, 4 parseable-unrepresentable,
13 strict-lossy fixtures).

- The formatter rejoins inline objects and arrays that were wrapped onto
  several lines, and collapses empty multiline strings to `()` / `(())`.
  It changes only whitespace and line breaks, and only when the result parses.

>>>>> lang=ru
## [0.9.0] — 2026-12-22

LSP использует `ktav` 0.9.* из crates.io с закреплённой версией 0.9.0.
Корпус `spec/versions/0.9/tests` содержит 240 valid, 165 invalid, 5 unrepresentable,
4 parseable-unrepresentable и 13 strict-lossy.

- Форматтер собирает inline-объекты и массивы, разорванные на несколько строк,
  и сворачивает пустые многострочные строки в `()` / `(())`. Меняются только
  пробелы и переводы строк и только если результат корректно разбирается.

>>>>> lang=zh
## [0.9.0] — 2026-12-22

LSP 使用 crates.io 上的 `ktav` 0.9.*，锁定版本为 0.9.0。
一致性测试使用 `spec/versions/0.9/tests`（240 valid、165 invalid、5 unrepresentable、
4 parseable-unrepresentable、13 strict-lossy）。

- 格式化器会重新合并被拆成多行的行内对象和数组，并将空多行字符串折叠为
  `()` / `(())`。只更改空白和换行，且仅在结果可正确解析时生效。

