# R7 云端输入核对

在包含本目录的项目提交上，从仓库根目录运行。需要 Python 3.8 或更新版本，只用标准库。把输出目录放在代码目录之外。

```sh
git rev-parse HEAD
python3 scripts/r7_cloud/preflight.py --output-dir /tmp/r7-dot-inputs
sha256sum /tmp/r7-dot-inputs/367-inputs.json
```

将实际提交号、命令的退出状态、输出文件和文件的 SHA-256 一并交回。输出中保留 64 位种子和随机数初值，请用支持 64 位无符号整数的工具读取，或直接交给 Python，避免表格软件或默认 JavaScript 数值转换造成精度损失。

脚本检查 100 个历史分片的 SHA-256、10,000 行原始记录与任务清单的逐行对应，以及每局的策略、种子、进程随机初值和商店声音开关。它重新判定中断、菜单缺项、状态异常或重复运行差异，核对全部 367 个编号，原样导出这些任务的输入。每项附历史分片、行号和轨迹摘要，可回查首次异常。

预期输出为 212 局中断、155 局自然结束但途中有异常。此次实际真机运行数和模拟器重放数均为零。历史基座文件位于 `calibration_src/experiments/compact_frontier193/SETTLED_INTERFACE.json`，记录了 S3118/A193 的旧接口。它只是运行依赖之一。Linux 候选版的回放和正式计数需另行使用同版可执行后端、输入资源及候选版入口。

## 在 Dot 已构建的 Linux 环境中启动统一候选版

准备一份可写的**独立运行树**，其根目录下应有 Dot 原先使用的 `experiments/`、`src/`、`scripts/` 和 Linux 编译产物。保留原来的 Python 环境及库路径。可直接使用自己的独立工作副本，包括 `/workspace` 下的目录。以下命令中的 `$R7_TEMP_RUNTIME` 指向这份副本，`python` 应为编译这些扩展时所用环境的解释器。

```sh
python -B scripts/r7_cloud/probe_runtime.py --runtime "$R7_TEMP_RUNTIME" --replay
```

脚本将仓库已有的 R3–R7 源码、按同名目录发布的数据和原始接口文件补到临时树，保留已有文件。如遇同路径源码冲突，会列出文件。随后它实际加载候选版并计算签名；通过后，从头运行种子 `991784430`，与原版记录核对第 19–22 步操作前后的血量、金币、牌组和菜单，再重跑整条心脏路线。只检查能否启动时省略 `--replay`。

交回控制台列出的独立回执目录。均成功时里面有 `STATUS.json`、`FIRST_REWARD.json` 和**本次新生成**的 `GYM_REPLAY.json`。失败时传回 `STATUS.json` 中的阶段、缺失文件或模块、完整错误。空白运行树首次实际导入会缺 `experiments.sa_calibration_round2`；复用 Dot 原有构建后，以该机器的实际错误为准。脚本校验仓库和运行树两侧的五份关键参考文件，包括原版菜单、837 步动作和对照基准。已有文件保持原样，数据不同会列出实际与预期摘要。

### macOS 与 Linux 的构建身份

历史环境的完整接口记录含平台构建清单摘要。底层扩展加载器还逐项校验构建回执、源码和动态库的字节摘要。Linux 编译出的 ELF 文件和 macOS 的 Mach-O 文件具有独立身份。若严格加载在此停下，应保留报错和真实 Linux 构建清单。跨平台验证需要独立登记 Linux 的源版本、编译参数、产物及依赖摘要，然后用相同的种子和操作比较首奖与整条路线的状态和合法动作。将实际通过的范围作为独立 Linux 结果记录。当前探针执行严格加载，未实现另一套平台注册。

在 Linux 构建目录上运行以下命令即可生成独立的 ELF 构建清单，`--build-log` 可重复传入命令日志或 `compile_commands.json`。如果构建日志已经丢失，可省略这一项并在交回时注明。输出记录实际二进制的 SHA-256、ELF 类型与架构、Python ABI、构建日志摘要以及能从源树核对的输入。原始编译命令保存在所给日志中，请随收据一并留存。

```sh
python -B scripts/r7_cloud/linux_receipt.py --runtime "$R7_TEMP_RUNTIME" --output-dir /tmp/r7-dot-inputs --build-log "$R7_BUILD_LOG"
```

首奖实跑追踪到 14 个动态库文件，同时读取 22 份与平台有关的构建记录（含基础后端清单）。清单单列多个同名产物、缺件及来源不同的情形。这个任务只盘点文件。计算跨平台的行为一致率要等到 Linux 加载器校验自身构建回执、实际加载候选版之后。

### 登记基础后端

在构建所用的 Linux Python 环境中，传入**基础** `sts_env` 与同次构建的 `sts_public_probe` 路径（相对于运行树）。后续手牌排序版本有同名库，请按构建记录区分。命令先核对原始源树和地图补丁的摘要，再从选定路径实际导入 ELF，读取原生观测版本、维数和动作数，检查探针入口。收据写到独立目录，记录实际加载的 Linux 二进制及编译日志，保留原版的历史构建文件。

```sh
python -B scripts/r7_cloud/register_linux_backend.py --runtime "$R7_TEMP_RUNTIME" \
  --backend "$R7_BASE_ELF" --probe "$R7_PUBLIC_PROBE_ELF" --build-log "$R7_BUILD_LOG" \
  --output-dir /tmp/r7-linux-base-contracts
```

输出为 Linux `backend_build.json` 和使用其摘要派生的 A193 接口契约。成功回执只证明基础后端真实加载以及 `4 / 1761 / 146` 布局验证通过。手牌排序内核、死亡队列和其他扩展各有自己的源码与构建约束。应逐层登记 Linux 身份并验证，再将整局输出与 Mac 的状态和动作序列比较。请勿以这两份文件替换 Mac 的历史回执，亦不要将基础后端登记计入首奖或 837 步回放数。

### 接入 Dot 工单中实际使用的手牌排序内核

针对 [工单 23 的 ELF 回执](https://github.com/sgsss998/laoming-task-os/issues/23#issuecomment-7350385705)，保留当次的 `linux_runtime/`、编译日志及原有源树。使用编译其扩展的 Linux x86_64 CPython 3.12 环境和已安装的 pybind11。

```sh
python -B scripts/r7_cloud/linux_hand_runtime.py --runtime "$R7_TEMP_RUNTIME" --output-dir /tmp/r7-linux-builds
python -B scripts/r7_cloud/probe_runtime.py --runtime "$R7_TEMP_RUNTIME" --linux-hand "$R7_LINUX_HAND_JSON" --replay
```

第二行的 `$R7_LINUX_HAND_JSON` 指向第一行新输出的 `LINUX_HAND.json`。构建器按工单公布的独立摘要校验 Linux 静态库、原编译日志和三份 hand-order ELF，逐项核对手牌构建的 C++ 源、Python 适配器和实际使用的 Env.h。它从同份静态库编译并实际导入缺失的死亡队列、牌堆顶部、事件报价、茶具四个扩展。完整命令和产物摘要写入新目录。回放进程将已验证的 Linux 构建用于对应的手牌排序和四种探针调用，未登记的加载请求仍使用原校验器。Linux 首奖、终局和首次差异均以实际回执为准。

如果要接入首奖实际加载的全部 14 个扩展，给第一条命令增加 `--existing-inventory <35234ab 的原始 LINUX_BUILD_INVENTORY.json>`。此模式会验证并复用该次 Linux 构建中另外四份通用 ELF。三个涅奥规则变体各自从 MIT 模拟器原始源码还原校准过的 GameContext.cpp，逐字节核对 Mac 记录，再用 Linux GCC 编译替换相应静态库中的一个目标文件，复查其余所有归档成员不变，最后链接并加载 Linux 模块。三个补丁的上游许可见 `calibration_src/patches/sts_lightspeed-LICENSE.md`。宽度、菜单、抽牌、状态流和终局均以实际回放结果判断。

Dot 已在 Linux 实际编译和导入四个扩展，并在工单回传登记 SHA-256 `d5193683877d23b3dc3bb3f3562582a6214a92ab7f9f0e2c68330cb5e22c2735`。可追加 `--registered-four <ca23493 的 LINUX_HAND.json>` 以复用这四个产物。保留该登记文件及其四个 ELF，避免重复编译。Dot 此次使用 pybind11 2.13.6；有多份头文件时，用 `PYBIND11_INCLUDE_DIR` 指明同一份。生成的源码在不同构建编号目录中时，工具以文件字节摘要验证和定位。

完整 837 步的 Mac 加载追踪另观测到物理选牌探针 `_public_grid193`，共 15 个扩展。带 `--existing-inventory` 的构建会一并编译这个探针，核对其既有 C++ 来源和构建记录，用同次 Linux 手牌排序内核链接。仅跑首奖时实际加载数仍按该次运行记录。

### 独立生成 Linux 的第一层静态接口

用正式登记得到的 `LINUX_HAND.json` 运行。此步骤在新目录中用 Linux 编译器编译并载入死亡队列观察器，计算 Linux 自己的 A193 和已结算接口。它还用公开源码及 Mac 历史回执的摘要重新计算历史接口，并在种子 1 的真实开局对照全部 3118 个状态值、193 位动作掩码和页面。

```sh
python -B scripts/r7_cloud/linux_frontier.py --runtime "$R7_TEMP_RUNTIME" \
  --linux-hand "$R7_LINUX_HAND_JSON" --output-dir /tmp/r7-linux-contracts
```

交回 `FRONTIER_EVIDENCE.json` 与生成的两份接口记录。该阶段的回执只覆盖一个开局。首奖及整局分别用后续候选回放结果计数。

回放还会在游戏首次遇到对应场景时编译临时 C++ 观察器。Mac 的完整路线记录中出现了 16 种单文件观察器和一个单独的第四幕规则库。Linux 回放把每个单文件观察器实际使用的源码、编译命令、基础库和 ELF 摘要写到回执目录的 `on_demand_observers/`。第四幕库在 `fourth_act/` 单独留证，核对生成的绑定源码与四个修改过的模拟器源码，对比归档中每个目标文件。这里使用原始模拟器的串行接口。Mac 的源码对照已完成，Linux 加载情况按新回执填写。

### 把 Linux 已通过的 A193 契约接入候选回放

保留工单 23 中 `69d669ac…` 的 15 模块登记目录及 `c925af2a…` 的开局回执目录。以下命令复用两份收据、此前已编译的死亡观察器和对应的 ELF。输出目录必须有空间容纳运行树的目录项及新编译的文件。

```sh
python -B scripts/r7_cloud/probe_runtime.py --runtime "$R7_TEMP_RUNTIME" \
  --linux-hand "$R7_LINUX_HAND_JSON" --derive-linux-contracts \
  --registered-frontier "$R7_FRONTIER_EVIDENCE_JSON" --replay
```

它先在独立目录从 A193 向上生成 13 层真实接口。每层使用原签名算法、重新读取上层收据并核对历史记录中的游戏规则版本、状态/动作宽度、动作坐标、卡表及动作协议。第一、二层额外和已通过的 Linux A193、SETTLED 两份接口逐字段复核。随后对旧版 v76 中写死的父接口摘要，核对原始源文件、全部跨平台契约字段和种子 1、35 的完整开局向量与合法动作，再在独立目录登记 Linux 自己的父摘要。已传入的历史运行树与原回执保留。交回 `LAYERS.json`、`V76_EQUIVALENCE.json`、`FIRST_REWARD.json`、`GYM_REPLAY.json` 和 `STATUS.json` 中本次实际形成的文件。若某层停止，回传最后完成的层、异常路径和完整回溯。

### Linux 固定 704 局

`linux_fixed704.py` 读取历史 V76 清单的原字节，并核对 704 个输入与同版 Mac 的逐局结果。每次正式开跑重新核验两个 V76 开局的完整状态和按钮、Linux 当前签名和构建回执。每个编号调用已发布的 `registered_unified_candidate.fixed704.fixed_play` 两次确定性回放，遇到原步数上限再调用同模块的 `play` 做双份续跑。同一行的动作、过程摘要、终局、步数、首次差异、菜单缺口和续跑结果均可与 Mac 参考逐字段比较。

只核 704 个输入：`python scripts/r7_cloud/linux_fixed704.py --preflight`。实跑前 8 个编号，命令如下。使用已装好 Linux 依赖、含 14 个原生模块的 Python。运行目录、回执输出目录和发布 checkout 要分开，以免复制工作树时递归包含输出。

```sh
python scripts/r7_cloud/linux_fixed704.py \
  --runtime "$R7_RUNTIME" --linux-hand "$R7_HAND_RECEIPT" \
  --registered-frontier "$R7_FRONTIER_RECEIPT" \
  --output "$R7_FIXED_EVIDENCE" --start 0 --stop 8
```

区间含起点、不含终点。首次结果确认后继续 8 至 704，中断时从第一个尚未完成的编号继续。每份 `builds/<身份>/rows/NNNN.json` 保留完整实跑与按需续跑，`SHARD_*.json` 记录首差。相同身份的已有文件可复核续用；跨构建须保留各自身份，合计时按原编号去重。历史 Mac 签名和 Linux 签名独立记录。原 R6 公开摘要省略了逐局动作，本入口读取 `fixed_inputs/r6-records.json.gz`，解压后 SHA-256 对应 V76 清单原签名 `4c9fb48f45c3e837ce4eedfcfe64b88dfb9104c685eb3040b1edcd034d49f03e`。

### 旧367局跨平台首差的逐步核对

随仓库提供的 Mac 逐步对照包括 886、1052、1166、1504 和 2069，共2619个决策边界。每个编号使用独立输出目录。脚本完整运行原策略两遍，再逐步回放真实动作，核对每个决策的状态、合法动作、掩码和整局轨迹 SHA。`FIRST_编号.json` 分别报告第一次公共状态差异、第一次策略动作分歧、两端实际签名和各自总步数。

其他原编号也可现场生成基准。在登记的 Mac 环境运行同一工具并追加 `--write-mac-witness`，把输出的 `编号.jsonl.gz` 交给 Linux，通过 `--mac-witness 文件路径` 指定。两端都从冻结的367局清单验证原记录，无需为每个编号修改工具。
```sh
python -B scripts/r7_cloud/trace_difference.py --index 886 \
  --runtime "$R7_RUNTIME" --linux-hand "$R7_HAND_RECEIPT" \
  --registered-frontier "$R7_FRONTIER_RECEIPT" --output "$R7_DIFFERENCE_886"
```

回传 `FIRST_编号.json`、`LOCAL_ROW_编号.json` 和 Linux 构建身份。一次诊断沿用原编号、原策略、原随机初值，计入原局的解释记录。

### 343 组合版旧 367 局的独立复测

`linux_343_cohort.py` 先核对 367 条 Mac 轨迹、原始随机输入、修正后的 30 份运行代码，以及完整的接口和两个开局状态。正式运行调用 `registered_combat_and_merchant_gifts.run.replay`，另以同版 `run.verify` 实际核对商店购入记录。每个分片输出 Linux 自己的构建回执、逐局全轨迹及差异。

```sh
python -B scripts/r7_cloud/linux_343_cohort.py --preflight
python -B scripts/r7_cloud/linux_343_cohort.py --indices 4925 493 \
  --runtime "$R7_RUNTIME" --linux-hand "$R7_HAND_RECEIPT" \
  --registered-frontier "$R7_FRONTIER_RECEIPT" --output "$R7_343_EVIDENCE"
```

首次实跑交回 `REGISTRATION.json`、`SHARD.json` 和两份 `comparison/*.json`，有错误时另附 `errors/*.json`。后续按 367 个原编号升序的位置分片，`--positions 0 64` 为前 64 个。每次运行分配新目录，从开场执行两遍。复测同一原编号时保留所有回执，并按编号统计。新随机万局单独排期。
