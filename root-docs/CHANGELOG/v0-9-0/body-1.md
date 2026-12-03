>>>>> lang=en
## [0.9.0] — Unreleased (release candidate)

- Source-bound, unpublished release candidate: `ktav-lsp` 0.9.0 exists
  only in this repository. The server pins the `ktav` core to the git
  revision `c1d569f60b7f64fe94b5f022082a52c0bcac194e` of
  `ktav-lang/rust`; the spec submodule will pin spec `6390786b`
  (0.9, tests tree `3946b170`); the vendored TextMate grammar matches
  upstream `914b2453` (syntax unchanged, metadata 0.9.0).
- Conformance corpus moves to the spec 0.9 tests tree: 228 valid,
  162 invalid (new `diagnostics09` and raw-byte UTF-8 vectors),
  5 unrepresentable, 4 parseable-unrepresentable, 13 strict-lossy.
- LSP, VS Code and IntelliJ versions align on 0.9.0. No 0.9 artifact is
  published anywhere; installation guides now document source builds
  (`cargo install --path lsp --locked`).
- Historical 0.8.1 evidence (regression suites, license reviews,
  changelog snapshots) is preserved untouched.

>>>>> lang=ru
## [0.9.0] — Не опубликован (release candidate)

- Source-bound, неопубликованный release candidate: `ktav-lsp` 0.9.0
  существует только в этом репозитории. Сервер закрепляет ядро `ktav` за
  git-ревизией `c1d569f60b7f64fe94b5f022082a52c0bcac194e` ktav-lang/rust;
  подмодуль spec будет закреплён за `6390786b` (0.9, дерево тестов
  `3946b170`); vendored TextMate-грамматика соответствует upstream
  `914b2453` (синтаксис не менялся, метаданные 0.9.0).
- Конформанс-corpus переведён на дерево тестов spec 0.9: 228 valid,
  162 invalid (новые `diagnostics09` и raw-byte UTF-8 векторы),
  5 unrepresentable, 4 parseable-unrepresentable, 13 strict-lossy.
- Версии LSP, VS Code и IntelliJ синхронизированы на 0.9.0. Артефакты 0.9
  нигде не опубликованы; руководства по установке описывают сборку из
  исходников (`cargo install --path lsp --locked`).
- Исторические доказательства 0.8.1 (регрессии, лицензионные обзоры,
  снапшоты changelog) сохранены без изменений.

>>>>> lang=zh
## [0.9.0] — 未发布（release candidate）

- Source-bound、未发布的 release candidate：`ktav-lsp` 0.9.0 只存在于本仓库。
  服务器将核心 `ktav` 固定到 ktav-lang/rust 的 git 修订
  `c1d569f60b7f64fe94b5f022082a52c0bcac194e`；spec 子模块将固定到 `6390786b`
  （0.9，测试树 `3946b170`）；随仓库的 TextMate 语法与上游 `914b2453` 一致
  （语法未变，元数据 0.9.0）。
- 一致性语料切换到 spec 0.9 测试树：228 valid、162 invalid（新增
  `diagnostics09` 与 raw-byte UTF-8 向量）、5 unrepresentable、
  4 parseable-unrepresentable、13 strict-lossy。
- LSP、VS Code 与 IntelliJ 版本统一为 0.9.0。0.9 的产物未在任何处发布；
  安装指南改为描述源码构建（`cargo install --path lsp --locked`）。
- 0.8.1 的历史证据（回归测试、许可证评审、changelog 快照）保持不变。

