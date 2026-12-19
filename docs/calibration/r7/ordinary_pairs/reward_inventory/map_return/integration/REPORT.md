# 大锅地图接入训练环境

旧版 3439 个状态值原位保留，新增 6 个值记录从地图返回大锅时还剩哪些药。动作仍是 224 个。按从零计数，额外敌人从 3323 开始，烟雾逃跑时钟在 3429，独立商店进程的 9 个数在 3430 至 3438，新增 6 个数在 3439 至 3444。

五局已有真机开发录像均从开局对到阵亡。合计 1216 个输入、22493 组字段、0 个实质差异。各局为 187、395、105、318、211 个输入。四处界面确认列在各局的 REVIEW.json。受控原版种子 15 的烟雾还原为 151、147、0 次更新，逃跑结束记为 0 条原版输入。旧比较器遇到后续版本标记时会漏认自动离场，新入口给原版判定器传入它核验的时钟布局。

历史种子 4000025 的开局至大锅共有 33 帧，其中 31 帧药栏为空。新旧版本全部 3439 个状态值逐项相等，新增六项均为零。原版同层的大锅喝果汁、丢烟雾弹、进入地图、返回、领取蒸馏混沌也一一核对。新地图分别记住三瓶和两瓶，回到原房后瓶子的身份、次序和可选动作都能复原。继续到下一层后记忆归零。另把 3 个历史种子的 12 个异常奖励菜单重走，65 个选项逐个执行。盗贼旧路线通过第 6 层营火时，新版多一次原版的“继续”，两边进入相同地图时的角色状态、药栏和按钮都已对过。

父版使用 process_room_and_chest。其他具有相同物理布局的 3439 版可用 compose.wrap(parent, parent.interface_signature())。新根模块导出 make_engine、make_session、interface_signature、checks，并导出 map_return_parent=parent。两个不同父签名已实际运行，同进程各自还原；错配签名和错误长度会被拒绝。

从项目根目录激活项目自带 Python，并采用项目的 PYTHONPATH 后，下列命令分别重走登记过的开发种子、固定 704、已有原版记录。三个入口均接受额外参数 --edition 已注册的新根模块名。

```sh
prefix=experiments.sa_calibration_round7.ordinary_pairs.reward_inventory.map_return.integration
python -m "$prefix.batch" discovery-cauldron-dev --count 200 --workers 2 --replay-cohort discovery-courier-200-v76
python -m "$prefix.fixed" --workers 2
python -m "$prefix.compare" experiments/sa_calibration_round7/background_native/development/random05/recording /private/tmp/r7-cauldron-comparison
```

本目录实际执行了一个开发样本和一个固定样本，两次重放均对到阵亡，开发样本也通过续跑检查。supplies 打法会建立多个规划会话，已知本目录的旧批跑入口在该打法会停，v77 的后续专用入口由主线接手。200 和 704 的完整结果以主线批次为准。五个真机开发样本和其他定向测试独立于正式一万局验收。
