# 三选一、奖励及后期首领合版

本版把十个曾经卡住的三选一场景、颂钵和套娃奖励、图书馆读书，以及第 50 层觉醒者和第 51 层双首领放进同一套模拟环境。模型仍读取 3,652 个状态值，可用 224 个动作。

十个旧卡点都按原种子和原操作走到现场，随后把当时允许的 39 条分支逐条执行，核对获得的牌、费用和结算。九个菜单各有三张牌和跳过，另一菜单仅有三张牌。十局用原来的打法从开局重跑，都走到了自然阵亡，最深到第 33 层。第 4939 局途中还有两处能继续玩的菜单警告。

两条领奖路线也按原走法从开局重跑。第 5965 局走到第 14 层，仍卡在盗贼死后的双钱袋和颂钵。第 7039 局过了套娃宝箱和图书馆，到第 29 层地精首领再次补兵时卡住。它们是另外两条路线。

十局原版记录共 2,117 个操作，都对到相同的阵亡终局，累计核对 39,267 组字段。八局全部一致。第九局保留 38 条尸体状态和 23 条其他状态记录。第十局最后一次结束回合后，原版还显示存活哨卫的攻击意图和伤害，模拟器另在一具尸体上保留了 4 层毒。最后的死亡楼层、生命和金币相同。以上统计来自已有的开发样本。

第 50 层的药栏、梦魇选牌和第 51 层的终局炫技计数使用相应的原版分支复验。具体动作、分母和尸体动画差异见本目录的 `CULTIST_PAIRED.json`、`DREAM_CHECKS.json` 和 `TWINS_COMPARE.json`。

## 运行历史开发批次

从项目根目录运行以下命令。分别启动时可按机器余量调整并发数。旧批和新批使用不同输出目录。万局严格沿用登记的每个种子、打法、进程随机数及商店音效设置，结果可逐局比较。

```sh
export PYTHONPATH=.:scripts:src:build:vendor/sts-lightspeed-toolkit
PY=.venv/bin/python
MOD=experiments.sa_calibration_round7.development_pairs.casualty_and_endgame
"$PY" -B -m "$MOD.campaign" development-casualty-endgame-200 --replay-cohort discovery-courier-200-v76 --workers 3
"$PY" -B -m "$MOD.fixed" run --workers 3
"$PY" -B -m "$MOD.campaign" development-casualty-endgame-10000 --replay-cohort discovery-mix-10000-process-v80 --workers 3
```

固定 704 局可用 `fixed verify` 核对，用 `fixed continue` 从步数上限续跑。预登记检查及两个子进程冒烟记录分别在 `REGISTRATION.json`、`SPAWN.json`。
