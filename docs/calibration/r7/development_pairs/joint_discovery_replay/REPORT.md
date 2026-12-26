# 历史开发种子统一复测

这一版把强盗战斗与领奖、商店丢药、小怪阵亡后的三选一、三个有领取顺序影响的奖励，以及第 51 层双首领战终局的炫技计数放进同一套环境。模型仍读取 3,652 个状态值，使用 224 个动作。

一万局沿用 v80 的每个游戏种子、打法、进程随机数和商店音效设置，逐条对齐到原先的位置。200 局沿用 v76 的独立开发名单。两份源登记均逐项校验过，篡改任一局的种子、打法、随机数或商店设置都会被拒绝。固定 704 局继续使用历代同一份固定走法及登记。

受控原版重放在第 51 层核对 20 个输入、21 个状态和 262 组字段。七个生成选牌场面执行了全部 27 个可用分支；另外三个缺乏支持的旧场面保持标记。颂钵、熔火之蛋和灵体外质的代表分支分别按原版操作核对。本版采纳的第 51 层证据到双首领战阵亡为止。

旧固定回归的 11 局、1,855 次输入与 22 个原有菜单警告都已检查。九局原版的 2,000 次输入按同种子复演到原阵亡层，37,053 组字段中，第九局仍保留 38 条尸体状态和 23 条其他状态差异。

目录里的 `REGISTRATION.json` 来自临时目录的完整 200 局和一万局登记测试；登记测试没有派发游戏。另在 `SPAWN.json` 记录了两局真实子进程试跑，固定种子走完 102 步，开发种子走完 153 步。实际大批按下列入口单独运行，产物会写入对应的批次目录。

从项目根目录运行，以下命令使用现有项目 Python 环境。

```sh
export PYTHONPATH=.:scripts:src:build:vendor/sts-lightspeed-toolkit
PY=.venv/bin/python
MOD=experiments.sa_calibration_round7.development_pairs.joint_discovery_replay
"$PY" -B -m "$MOD.campaign" development-joint-rewards-200 --replay-cohort discovery-courier-200-v76 --workers 3
"$PY" -B -m "$MOD.fixed" run --workers 3
"$PY" -B -m "$MOD.campaign" development-joint-rewards-10000 --replay-cohort discovery-mix-10000-process-v80 --workers 3
```

重复运行同名 200 或一万局会核对已有登记并仅处理尚未完成的游戏。固定 704 的校验命令是 `fixed verify`，对到达步数上限的局可使用 `fixed continue`。三项均属于历史开发复测。
