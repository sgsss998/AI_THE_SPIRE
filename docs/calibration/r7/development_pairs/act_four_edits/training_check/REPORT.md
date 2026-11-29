# 第四幕规则进入静态搜索和原生批运行的定向验证

同一组修正可以编进独立静态库，供 C++ 搜索器和原有的原生向量运行器使用。实测为静默猎手 A20、第四幕盾兵与矛兵及腐化之心，匹配本机原版客户端开启 BaseMod 修正的配置。模型权重和训练任务均未运行。

## 测了什么

- 八条原版实战路径有53个玩家输入、61个前后状态。用完整的模型接口读取，每个状态的3,652个状态值、224个动作位置、终局和未核验标记与已经对过真机的 Python 公共版一致。串行静态库和 OpenMP 版本分别复验。
- 在53个决策点，把当时的261个可选操作逐个在克隆里执行。原生向量输出的1,761个底层状态值、146个动作位置、全部牌堆物理顺序、怪物、生命、能量和终局标志逐项比较。满选时换牌在底层分两步。261个选择共执行269次原生操作，其中241次可在 C++ 搜索树中直接结算，28次属于选牌界面的点选、换选和取消。
- 旧搜索器在六个菜单中共漏18个物理选择。生存者的弃牌搜索默认只考虑最左一张，心脏战中相邻同名的两张致命毒药也被合并。新搜索器在这两场战斗枚举每个真实卡位。另编译一个独立 C++ 调用者，只链接交付的静态库，逐菜单核对所有候选，漏项和多项都为零。
- 七种不同战斗位置放进同一批次，其中包括盾兵加甲、两种虚无牌耗竭顺序、玩家被击败及玩家1血杀心脏。串行测试执行正序及倒序，OpenMP 分别用1个、2个线程执行两种顺序。逐槽验证终局状态、胜负、下一局种子、自动重开和记录取走。步数截断与正常死亡有独立检查；在步限当次通关仍计为胜利。另对两个普通开局各走160步，并保留普通三钥第50层首领的隔离对照。
- 原版最后击败心脏后还按一次继续才显示第57层胜利结算。模拟器在第56层最后一次战斗操作后给出胜利。这次向量实测保留了该胜利帧，随后只重开已经结束的槽位。

## 今后如何选择入口

仓库根目录使用已有虚拟环境。普通构建和复验命令如下。

```sh
export PYTHONPATH=scripts:src:build:vendor/sts-lightspeed-toolkit:.
.venv/bin/python -m experiments.sa_calibration_round7.development_pairs.act_four_edits.training_check.build --output /tmp/spire-fourth-serial
.venv/bin/python -m experiments.sa_calibration_round7.development_pairs.act_four_edits.training_check.build --output /tmp/spire-fourth-openmp --openmp
.venv/bin/python -m unittest experiments.sa_calibration_round7.development_pairs.act_four_edits.training_check.test_native
```

- C++ 搜索器链接生成的 `libsts_fourth.a`。调用 `build.open_build(directory).Batch(...)` 使用原仓的 `VecEnv::step`。该批入口交付底层 S1761/A146。训练器如使用完整 S3652/A224，继续使用 `compact.wrap(parent, folder=directory)` 的公开模型接口。两个尺寸不能直接接到对方输入端。
- `BUILD.json` 保存内核与构件指纹。默认串行与可选 OpenMP 分别有自己的签名。输出目标须为空；构建完成才替换目标，原来的内核、搜索器和环境依赖均保留原状。
- `RESULTS.json` 保存静态搜索、Python克隆和真实向量运行器的逐步结果。`LINKED.json`、`LINKED_OPENMP.json` 保存独立链接的搜索菜单和完整模型接口检查。`HISTORICAL_MENU.json` 留存旧搜索器漏项。`SERIAL.json`、`OPENMP.json` 分别给出每槽复核结果。`ORDINARY.json`、`OUTSIDE_BOSS.json` 检查变更范围外的普通路线。
- 本次通过范围是以上实测位置、动作与配置。完整 S3652/A224 尚须通过公开模型接口构造；原生批入口直接返回 S1761/A146。性能吞吐和全游戏的训练准入仍待相应测试。
