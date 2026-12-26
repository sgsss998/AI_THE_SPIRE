# 193、223、224 个动作的批跑与原版对照

运行前将 PYTHONPATH 设为 scripts:src:build:vendor/sts-lightspeed-toolkit:. ，使用项目 .venv 的 Python。

| 用途 | 运行入口 |
| --- | --- |
| 固定 704 局 | python -m experiments.sa_calibration_round7.seven_runner.regression --edition experiments.sa_calibration_round7.seven_positions --workers 3 |
| 开发批跑 | python -m experiments.sa_calibration_round7.seven_runner.campaign 开发批名称 --edition 模块名 --count 局数 --workers 3 |
| 冻结、登记新种子 | python -m experiments.sa_calibration_round7.seven_runner.register --help |
| 隐藏窗口原版采集 | python -m experiments.sa_calibration_round7.seven_runner.collect --help |
| 逐步比较原版自然档 | python -m experiments.sa_calibration_round7.seven_runner.native 录制目录 --acceptance-manifest 验收清单 |
| 验收 | python -m experiments.sa_calibration_round7.seven_runner.gate train --help |
| 复验宽度和原版对照 | python -m experiments.sa_calibration_round7.seven_runner.verify 及 python -m experiments.sa_calibration_round7.seven_runner.paired_evidence |

先装七实体合同，再在其上装烟雾读钟。每局从签名读取 S、A 的宽度；卡牌及药水对第六和第七物体的目标占 193 到 222，223 为自动等待，每次会另存实际原版输入数。通过独立核验的原版自动离场不增加玩家输入数。每个新增动作都有两端状态的指纹，选目标记录实体行，等待记录前后剩余时钟。

两个自然开局的双分裂种子在旧接口都卡住。V46 扩充候选、官方 V50 及带烟雾候选覆盖这两局的六次复验；两株史莱姆的位置和公开动作选择均与原版命令取证吻合。测试还故意删除收据、篡改目标或伪造编号，验收均拒绝。[八次旧新宽度对照](WIDTHS.json) · [原版实际手牌和药瓶命令](../double_split/NATIVE_COMMANDS.json)

独立的两条历史原版自然档共 582 次原版操作，旧与新接口分别完成 10,711 个字段组比较。两侧每一步的真实命令、模拟动作、执行结果及首项异常相同。两条旧档仍各有一处最早的原版选项绑定缺口，分别是第 43 和 71 次；两份记录均属于开发复验。[逐步绑定记录](PAIRED.json)

官方 V50 驱动另跑了两个固定策略、两个生存策略，合计 400 步，全部走到特设 100 步上限。该冒烟批不计正式验收；最终训练放行仍需冻结后的新 1 万局和独立原版抽查。当前采集器额外识别静默史莱姆两次分裂这一种七实体阵型，其他七实体排列会暴露为未验证。
