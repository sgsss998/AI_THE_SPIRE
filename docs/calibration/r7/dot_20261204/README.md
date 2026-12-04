# 12 月 4 日跨平台复跑

[`RECEIPT.json`](RECEIPT.json) 按 Dot 的结项评论登记 Linux 汇总和八处分岔，Linux ZIP 的 SHA-256 来自该回执。[Dot 结项](https://github.com/sgsss998/laoming-task-os/issues/23#issuecomment-7385011830)

[`VERIFIED_MAC.json`](VERIFIED_MAC.json) 从 GitHub 已发布的 Mac 候选版档案重新核对 81 条问题局。用同一批 Mac 动作数加上 Dot 报告的八局长度差，合计 20,934。每条路线的哈希都与已审计清单核对过。

[`MAC_FRAMES.json`](MAC_FRAMES.json) 登记八份本地重新执行得到的状态和可用操作，每局从初始界面保存到停点，轨迹指纹须与已发布的 Mac 原轨迹一致。八个分岔画面均支持两边报告的选择。

[`MAC_ALTERNATIVE_ACTIONS.json`](MAC_ALTERNATIVE_ACTIONS.json) 从每个相同的 Mac 局面分别执行两个动作，八局的下一帧都不同。两台机器应从同一前缀执行同一动作后再比较结果。

从项目仓库执行以下命令重新核对。

```sh
python3 scripts/r7_cloud/audit_dot81.py
```

在已初始化的 R7 运行环境中，用对应的 Linux 候选模块固定重放这八条 Mac 动作。输出会写明首个不同的状态字段、动作掩码或页面。步骤 `inputs_applied` 从 0 数，回执中的 `first_reported_policy_divergence` 从 1 数。

```sh
python3 scripts/r7_cloud/dot81_witness.py replay-review.json --compare --entry "$R7_LINUX_EDITION"
```
