# R7 冻结和训练放行

`gate.py prefreeze` 核对当前版本、开发异常、旧反例和后期实证。`gate.py train` 重做这些核对，再检查提交中的代码、未用过的正式一万局及真机原始记录。两者缺证均返回退出码 2，报告的 `blockers` 给出首先需要处理的事项。只有训练检查全部通过，`training_allowed` 才为真。

## 本轮工程门槛

[预注册清单示例](gate_suite.example.json) 还含占位数据。签署正式清单前，项目负责人应补全历史种子清单、旧反例、已发现的问题和逐案证据。这份示例不生成种子，不构成冻结。

- 一万局从开局走到胜利或死亡。按每局和每个分片检查实际种子、打法、动作、逐步检测状态、终局和独立重复结果。动作缺口、部分动作掩码、首个内容差异、错误终局、超时、重复失败均阻断。
- 至少三局由真机留空开局，每局独立录到自然终局。预注册位置为第 0、3333、9999 号任务，下标从零开始。把三个新种子与原始操作指纹填入对应任务，打法写 `native_transcript`。这三局同时计入一万局。模拟器实际执行的每个动作必须等于原版记录映射出的动作，包括同一次按键真正触发的额外出牌。已验证仅为界面确认的步骤保留明细。
- 模拟批内自然走到第 1、2、3 幕各至少 10 局，第 4 幕至少 1 局。场景来自全局逐步记录，定向摆局单独计数。原版配对证据要有四幕首领，其中第四幕须见活着的腐化之心。洗牌、多目标选敌或攻击、两件遗物共同生效分别至少一组。门槛在冻结之前确定。
- 证据区分自然原版、定向原版、原引擎定向规则和固定回归。首领必须有对应幕、首领房和活着的首领。洗牌核对多张具体卡从弃牌堆回到抽牌堆。多目标核对真实受击对象或原版对象回调。遗物组合须看到两件实际改变计数，或有独立原版回调表明具体遗物及实际效果。
- 开发种子清单要覆盖 R7 的开发批次、R6 历史清单、旧 704 局和已有 R4/R6 原版种子。一万局种子互不相同，且与开发清单无交集。每次开发报告中的异常都要落到具体的种子、步序轨迹和已修问题，当前版仍重现的实质性异常阻断。

## 接入文件

所有人工传入的资料引用均含项目相对 `path` 和 SHA-256 `sha256`。读取 JSON 某一值时另附 `pointer`，语法沿用 JSON Pointer，例如 `/steps/0/hp`。

| 文件 | 必需内容 |
| --- | --- |
| 预注册 SUITE | 采用示例的完整 v1 结构；种子来源中的 `pointer` 指向整数种子数组，或额外用 `seed_key` 指定每行种子字段。|
| 开发证据 dossier | `suite_sha256, edition, environment, development_scan_complete, issue_ledger, discovery_reports, case_receipts`。报告与各项凭据以路径和哈希登记。|
| 问题台账 | `inventory_complete, unclassified_occurrences, issues, occurrences`。每个问题含 `id, status, case_ids`；已修状态为 `fixed`，已证实纯界面差异为 `verified_presentation_only`。每次旧异常含 `manifest_sha256, index, trace_sha256, issue_ids`。|
| 逐案凭据 | `id, edition, state_sha256, complete, unresolved, mode, checks, mechanisms`。每项 check 含 `name, original, candidate`，两侧必须引用不同证据文件。mode 取 `natural_original,targeted_original,directed_retail_rule,permanent_regression` 之一。|
| 机制原始记录 | 对逐案凭据声明的每个机制，`mechanism_sources` 提供 `before` 原版局面引用；洗牌、多目标、组合遗物另有 `after`。多目标可提供 `invocation` 指向原版 useCard 的对象身份回调；组合遗物可提供 `triggered` 回调引用，含实际遗物、钩子、效果和触发标志。|
| 冻结信息 FREEZE | `edition, environment, suite_sha256, input_hashes, release_commit, created_utc, gates.release_files`。参照下面的提交映射说明。|
| 正式 manifest | `purpose=acceptance, created, freeze_sha256, environment, input_hashes, jobs`，每个任务含 `index, seed, strategy`。三个预注册任务还要有 `native_trace_sha256`，取自原版 `ACTIONS.jsonl` 原字节。|
| 正式 RESULT 和分片 | 读取现有 campaign 的 RESULT 及 100 份每份 100 局的数据。核对总数、终局、策略分布、总动作数、最高层及每片内容哈希。|
| 原版样本目录 | 位于 SUITE 预注册的位置。保留 START_INPUT、原版开局/种子/存档回执、输入/输出流、原版回调、自然终局、首次比较凭据和 COMPARISON。闸门会重新执行独立比较并对照已有报告。|

`gates.release_files` 的键与 `input_hashes` 逐个对应。第一方源文件用 `{"kind":"tracked","git_path":"calibration_src/experiments/.../session.py"}`。游戏 JAR、第三方本地扩展等安装依赖可用 `{"kind":"external_runtime","git_path":"calibration_src/locks/native.json","sha256_pointer":"/retail_sha256"}`。检查直接读取指定提交中的 Git 对象，比对源文件字节，或读取提交中依赖清单的具体指纹。第一方源码不能改标为安装依赖。

## 运行方式

```shell
python -m experiments.sa_calibration_round7.acceptance.gate prefreeze --suite SUITE.json --dossier DOSSIER.json
python -m experiments.sa_calibration_round7.acceptance.gate train --suite SUITE.json --dossier DOSSIER.json --freeze FREEZE.json --manifest RUN/manifest.json --release-repo PUBLISHED_CHECKOUT --output report.json
```

训练调度器可在第二条末尾加 `--exec-training TRAINER ARG...`。检查失败时训练程序不会启动；完成核验后原样传入参数、返回训练程序自己的退出码。回归入口为 `python -m pytest -q experiments/sa_calibration_round7/acceptance/gate_test.py`。测试仅在临时目录创建合成数据和临时 Git 提交。
