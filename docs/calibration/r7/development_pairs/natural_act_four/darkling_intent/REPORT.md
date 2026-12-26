# 黑球连续攻击少显一次

第 35 层两个黑球当时都要各打两下，每下 11 点。模拟器的战斗结算原本就会打两下，交给模型的敌方意图却写成各打一下。这会让模型把 44 点来袭看成 22 点。第 41 层同一错误再次出现，另一只黑球 9×2 显示为 9×1。

种子 991784430 的两次后台原版普通开局，在这两场战斗记录到 54 个相同的决策局面，含 74 次单击和 22 次连击的可比较读数。修复按敌人实体及其当前招式处理，仅在公开的攻击意图栏填入正确次数。隐去意图、死亡、复活等待和单次攻击使用原有读数。

旧版和修订版分别从涅奥执行了全部 837 个动作并击败心脏。逐帧比较 3652 个状态值和 224 个可选动作，只有上述 16 帧的 22 个攻击次数发生变化，所有变化都与两份零起点原版一致。保留了原版战斗与招式选择方法的校验值。

正式组合入口为 darkling_intent.candidate.wrap(parent)。测试用工作目录提供的 Python 环境运行。

```sh
PYTHONPATH=scripts:src:build:.:vendor/sts-lightspeed-toolkit .venv/bin/python -B -m experiments.sa_calibration_round7.development_pairs.natural_act_four.darkling_intent.verify
```
