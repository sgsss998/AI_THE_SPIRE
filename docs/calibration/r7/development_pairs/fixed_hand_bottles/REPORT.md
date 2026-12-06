# 固定 704 局里三种手牌选取时的药水

三局一共出现五次警告。新版补齐了净化时喝赌徒特酿、在“计划妥当”保留牌时喝再生药水的操作。生存者弃牌时本就能喝混沌药水和对颚虫用毒药，现可分别核对两瓶的目标、先后顺序及结算，取得完整可选操作。

| 登记种子 | 位置 | 原版和模拟器得到的结果 |
|---|---|---|
| 3000036 | 一层，第 18、19 步 | 净化剩打击、防御两张牌。先喝赌徒特酿，再消耗防御，会打开新的弃牌窗口。弃掉打击后抽出另一张打击，两张的实体编号分别为 2、5。把两张牌都放入净化的已选区后再喝，瓶子消失，原版和模拟器都不会再开弃牌窗口。丢掉药水也不会产生效果。 |
| 7000006 | 一层，第 8 步 | 生存者要从五张实体里弃一张。两张防御的编号分别为 7、8。混沌药水在确认前抽出敏捷药水、液态记忆并按顺序排队；毒药只可指定场上唯一的颚虫。两瓶都喝，确认后两条空槽都补上，颚虫中 6 毒。保留毒药时只收到敏捷药水。故意选第二个怪物，原版回报越界，手牌、队列、药水和随机数保持原值。 |
| 17000036 | 五层，第 143、144 步 | 玩家还有 34/71 生命、136 金币和 10 格挡。带虚弱的盗贼本次攻击 8。保留生存者或一张也不保留，喝药后都要等到确认才得到 5 层再生；下回合开始仍是 34 生命、116 金币。丢掉再生药水后生命及金币相同，再生为 0。 |

三条登记路线从开局照旧行动到阵亡，分别走到第 8、12、6 层。共比对 604 个状态，旧路线上的游戏状态、页类及终局完全相同。原版分支是从对应种子恢复精确战斗局面后实际操作的 11 条独立分支，共记录 61 个原版状态。这三局的全程同轨比对使用修复前后的模拟器。

原版记录保留卡的唯一标识、手牌和三个牌堆、选中区、怪物、药栏、药水随机数，以及未结算操作的顺序。模拟器会逐项检查这些字段。其他药栏组合及未验证的警告沿用原先处理。

运行入口为 `candidate.wrap(parent)`，观察与动作宽度沿用父版。开发母版见 `edition.py`。从项目根目录运行，Python 路径与项目其他测例一致。

- `python -m experiments.sa_calibration_round7.development_pairs.fixed_hand_bottles.source` 重新取登记种子位置与药水随机数。
- `python -m experiments.sa_calibration_round7.development_pairs.fixed_hand_bottles.original` 在独立后台原版房间重新产生全部 11 份记录。
- `python -m experiments.sa_calibration_round7.development_pairs.fixed_hand_bottles.rules` 读取原版规则。
- `python -m unittest experiments.sa_calibration_round7.development_pairs.fixed_hand_bottles.test_hand_bottles` 重放正反例。
- `python -m experiments.sa_calibration_round7.development_pairs.fixed_hand_bottles.verify` 重算三局及 11 条原版分支的总报告 `RESULT.json`。
