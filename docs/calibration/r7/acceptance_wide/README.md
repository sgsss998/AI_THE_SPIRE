# 3445 状态、224 动作的训练和验收入口

**网络已经能接，环境仍需验收。** v77、v78 均通过真实 Gymnasium 和 MaskablePPO 的前向、合法动作执行、权重保存和重新载入。两次前向的参数完全相同。本轮优化器更新 0 次。GitHub 仓库旧训练脚本默认使用 2945/179，本地 v7 使用 143399/189，底层模拟器的 Gym 使用 1761/146。新入口对齐全部 3445 项和 224 个动作。旧权重、缺少签名的权重、宽度相同但字段版本不同的权重均拒绝载入。

开发种子 4000025 的大锅地图此前尚有三瓶药。网络读到状态末六项 [1,14,20,18,0,0]，同时保留原来的九项进程随机数和声音条件。掩码显示 110、176 可选，网络选了 110，实际进入新一层，返回记忆随之清零。另一个已知种子完整重放 153 步，从开局走到阵亡。无效动作在移动游戏前拒绝。Gym 的状态与真实动作菜单必须完整，真实阵亡和胜利使用游戏终局记录，异常不会返回模拟终局奖励。当前奖励沿用项目自带 Gym 的 RewardConfig，包括每个新楼层 0.01、通关和心脏的默认分值。推理、掩码及具体结果见 TRAINER_PROBE.json、V78_TRAINER_PROBE.json 和 GYM_CONTROLS.json。

**v77 固定 704 局全部阵亡，另有 11 局的菜单仍漏了 17 次选项。** 其中原先被步数限制截下的 11 局全部续完，各自独立跑两遍，3,311 个旧前缀帧原样重现，共新增 269 次操作。这组续跑没有缺失选项。续跑证据在同版 regression 目录的 CONTINUED_CAPS.json。旧反例、当前发现批、704、真机、自然阶段覆盖分别审计，缺一项都不能签发训练许可。六局已录完的开发原版共有 1,339 个输入、24,800 组字段比对，全部重放至阵亡。正式批测工作进程、原版抽样和训练放行使用同一份原版对象判读，并逐局核对进程记录。第六局速度药水的临时敏捷损失和乐加维林睡眠期间的易伤全部对上，10 个故意改错数值的反例全部被拒绝。三项入口和前后两轮的比较字段相同。详见 SIX_DEVELOPMENT_ORIGINALS.json。正式验收仍需冻结后采集三个新原版。VERIFIED.json 包含 200 个开发进程的核对、10 个多会话样本、3 个旧反例和 14 个拒绝用例。

### 接入和执行

从紧凑环境项目根目录运行。本机验证使用项目的 Python 3.12、原有 NumPy 和独立环境中 requirements.txt 钉住的 Gymnasium、MaskablePPO 及 PyTorch。不需更改游戏安装。所有文件名的默认相对位置均从该项目根目录计算。

```sh
export PYTHONPATH=.:scripts:src:build:vendor/sts-lightspeed-toolkit
prefix=experiments.sa_calibration_round7.acceptance_wide
edition=experiments.sa_calibration_round7.returned_shop_and_card_identity
python -m "$prefix.trainer" probe --edition "$edition" --cohort discovery-courier-200-v77-audited --index 0
python -m "$prefix.fixed" verify --edition "$edition"
python -m "$prefix.fixed" resume --edition "$edition" --workers 2
python -m "$prefix.fixed" continue --edition "$edition" --workers 2
```

同宽候选通过根模块声明自己的 map_return_parent。入口重新核对父模块完整签名、七个怪物槽位、烟雾时间位置、九个进程坐标、六个可逆奖励坐标。在计划和实际对局同时建立多个会话时，记录贡献受审帧和完整轨迹的实际会话。native_transcript 按既有原版实际指令重放。录制未观测的进程随机数保留未知。

未来正式流程使用相同入口。当前未冻结、未登记、未抽取正式种子。下面的 suite、dossier 等参数均需指向当时的真实文件。代码会读取并复核原件。dossier 沿用 acceptance/gate.md 的格式，environment 用 runtime.environment(edition)，并用 wide_oracle_report 指向同一版旧反例报告的相对路径及 SHA256。发布映射还需钉住 trainer_project_inputs、native_project_inputs、训练依赖清单及所有 runner_sources。当前工程下限为至少 3 局全新的留空种子实录、1 万个互斥验收种子、第一至三幕各自然到达 10 局和第四幕 1 局，以及套件中每项机制至少一组原版证据。

1. 用 gate prefreeze 重核开发证据。通过后，register seal 显式签出冻结文件。拒绝时不会写出文件。
2. 冻结后按登记槽 0、3333、9999 在后台开三个全新、留空种子的原版游戏，先录至自然终局。调用 register register 核对三份记录并登记整批，在独立 acceptance- 目录保存不可覆盖的 manifest。
3. 调用 native 对每个完整原版录制写入首次比较时间，并逐步比较。用 run 执行或继续已登记的正式批次。检查固定 704 的续跑、实际会话登记、历史反例、每幕覆盖数、全部 1 万局自然终局，以及三个原版从头到尾的独立比对。
4. 只在训练准入通过后运行 trainer train。该命令每次都重新检查实际证据。模型可从零开始，或从同一完整接口、算法、依赖版本签名的检查点恢复。输出须为新文件，训练用新种子排除验收种子。
   
```sh
python -m "$prefix.gate" prefreeze --suite "$suite" --dossier "$dossier"
python -m "$prefix.register" seal --suite "$suite" --dossier "$dossier" --release "$repository" --commit "$commit" --mapping "$mapping" --freeze "$freeze"
python -m "$prefix.register" register --suite "$suite" --freeze "$freeze" --folder "$batch"
python -m "$prefix.native" "$recording" --freeze "$freeze" --manifest "$batch/manifest.json"
python -m "$prefix.run" --freeze "$freeze" --manifest "$batch/manifest.json" --workers 2
python -m "$prefix.gate" train --suite "$suite" --dossier "$dossier" --freeze "$freeze" --manifest "$batch/manifest.json" --release-repo "$repository"
python -m "$prefix.trainer" train --suite "$suite" --dossier "$dossier" --freeze "$freeze" --manifest "$batch/manifest.json" --release-repo "$repository" --output "$new_checkpoint" --timesteps "$steps" --process-master "$training_process_master"
```
