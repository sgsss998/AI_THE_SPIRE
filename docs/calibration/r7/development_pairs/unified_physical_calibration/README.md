# 静默猎手 A20 联合校准版

公开模型读取 3,652 个状态值，可用动作编号范围为 0 至 223。使用 `gate.open_registered()` 会核对完整版本，并在同一个引擎上创建会话。训练前的跑批、固定策略和离线重放均使用 `edition`。跑历史录像时沿用原来的进程随机初态和商店音高设置。

窄接口从 `floor_ten_shop.core_entry` 开始。它已包含第十层商店、宝箱、带药遗物的锻造和蘑菇战奖励。随后依次接入带荆棘的史莱姆分裂、精英掉落香炉、蘑菇战的弃牌选择及其配套奖励、第二幕事件选牌、星盘诅咒牌池、第四幕原版战斗内核和觉醒者复活留牌。再依次增加进程随机数、地图返回、神气制胜计数和单张牌的附加数值。原有觉醒者、唐努和德卡的后期规则在神气制胜这一层安装。

## 复跑

从项目根目录运行。并行数扩大前可先用一个工作进程核对。

```sh
export PYTHONPATH=scripts:src:build:vendor/sts-lightspeed-toolkit:.
pkg=experiments.sa_calibration_round7.development_pairs.unified_physical_calibration
.venv/bin/python -m "$pkg.gate"
.venv/bin/python -m "$pkg.check_registration"
.venv/bin/python -m "$pkg.counterexamples"
.venv/bin/python -m "$pkg.campaign" development-unified-physical-200 --replay-cohort discovery-courier-200-v76 --workers 2
.venv/bin/python -m "$pkg.fixed" run --workers 2
.venv/bin/python -m "$pkg.fixed" resume --workers 2
.venv/bin/python -m "$pkg.fixed" verify
.venv/bin/python -m "$pkg.fixed" continue --workers 2
```

开发批用相同名称再次运行即可从记录的位置续跑。固定批用 `resume` 恢复，`continue` 会拿初始随机状态重新走满原来的 300 步，确认轨迹一致，再走到死亡或胜利。两批相互独立。

原有 10,000 个种子属于开发样本。`check_registration` 核对种子、策略、进程随机数和音高，不发起对局。正式启动这批时使用同一 `campaign` 入口，将 `--replay-cohort` 设为 `discovery-mix-10000-process-v80` 并使用独立结果目录。

## 证据

`INTERFACE.json` 记录当前及父版本和七种被拒绝的错配。`REGISTRATION.json` 记录两个开发名单的原始指纹。`STARTED.json` 来自两个实际工作进程的第一份完成记录。

`PROOF_fourth.json` 是后期定向实验。静默和敌人从双方相同的第四幕局面开始。击杀心脏后，模型在第 56 层以 1 血返回胜利，原版另按一次继续，在第 57 层显示同样的 1 血胜利。`PROOF_second_boss.json` 和 `PROOF_rebirth.json` 使用普通开局的完整路线到第三幕，分别核对双 Boss 阵亡结算和觉醒者复活时留牌。两种起点分别留存。
