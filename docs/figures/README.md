# 静默猎手 A20 · 图表数据

[返回项目首页](../../README.md) · [整局实验记录](../2026-12-17_SILENT_A20_PROGRESS.md) · [持续更新的日志](https://github.com/sgsss998/AI_THE_SPIRE/blob/codex/silent-a20-sa-r7/docs/calibration/r7/PROGRESS.md)

## 第一幕通过率

![固定开发开局的第一幕通过率变化](act-one.svg)

横轴为 2026 年 12 月 17 日各版首次报告第一幕结果的 GitHub 提交时间，按上海时间取到分钟。点击版本号可查看当时的变更。纵轴为确认进入第二幕的开局数除以全部 256 个开发开局，失败、未决和中断都保留在分母内。

| 版本 | 时间 | 进入第二幕 | 通过率 |
|:--|--:|--:|--:|
| [RC1](https://github.com/sgsss998/AI_THE_SPIRE/commit/3dd3cacf5259ea6aab6ff30f6d800c83da7f505d) | 00:21 | 49 / 256 | 19.14% |
| [RC2](https://github.com/sgsss998/AI_THE_SPIRE/commit/9d3b0cab8588d16323293b382758c3160d109eda) | 00:54 | 73 / 256 | 28.52% |
| [RC3](https://github.com/sgsss998/AI_THE_SPIRE/commit/54a974c8b5b5d5604dc5ee26fa8dfa0736aac117) | 01:44 | 110 / 256 | 42.97% |
| [RC4](https://github.com/sgsss998/AI_THE_SPIRE/commit/707a452feae0b7fa0dba5a5adae5dff1a55393aa) | 02:10 | 119 / 256 | 46.48% |
| [RC5](https://github.com/sgsss998/AI_THE_SPIRE/commit/98538bf7a333b4e3f5cff212c35002cf65bbb518) | 03:01 | 135 / 256 | 52.73% |
| [RC6](https://github.com/sgsss998/AI_THE_SPIRE/commit/4aa3a00a16d31281a2c76e3640b647cf210767bd) | 03:28 | 146 / 256 | 57.03% |
| [RC7](https://github.com/sgsss998/AI_THE_SPIRE/commit/617113f9cdf56d058ff418ed2bb2836dcf6b09bf) | 04:07 | 153 / 256 | 59.77% |
| [RC8](https://github.com/sgsss998/AI_THE_SPIRE/commit/0ddef39a8bad5b3406a1dd08a82b79a26346f9bf) | 04:36 | 160 / 256 | 62.50% |
| [RC9](https://github.com/sgsss998/AI_THE_SPIRE/commit/820658b8409165db06b4ba70997cd2b47110154b) | 04:52 | 164 / 256 | 64.06% |
| [RC10](https://github.com/sgsss998/AI_THE_SPIRE/commit/81b8d87ee2361bf9f95cb0e6d048ad1fcaff190e) | 05:52 | 167 / 256 | 65.23% |

这 256 个开局反复用于开发。后期会保留先前通过的路线，搜索量也有变化。RC10、RC11、RC12 另行登记的 96、72、60 局使用不同的开局，单独列在首页，不接到这条曲线上。

## 首场普通战的累计训练胜率

![累计训练用时和首场普通战胜率](training.svg)

2026 年 12 月 12 日，两段连续训练分别完成 20 批和 176 批，每批 512 个环境步。横轴累计各批采样与模型更新的用时，不含初始化、存档和两段之间的等待。纵轴是截至当批的累计胜场除以已结束的训练战斗数。每个点都包含之前各批，不能把各行相加。

| 累计训练分钟 | 环境步数 | 累计胜场 / 已结束 | 累计胜率 |
|--:|--:|--:|--:|
| 0.91 | 512 | 8 / 15 | 53.33% |
| 2.17 | 2,048 | 37 / 63 | 58.73% |
| 4.75 | 4,096 | 90 / 128 | 70.31% |
| 7.60 | 6,144 | 158 / 200 | 79.00% |
| 10.40 | 8,192 | 249 / 292 | 85.27% |
| 13.95 | 10,240（G0） | 353 / 397 | 88.92% |
| 19.16 | 15,360 | 614 / 660 | 93.03% |
| 24.27 | 25,600 | 1,175 / 1,225 | 95.92% |
| 27.23 | 38,400 | 1,888 / 1,938 | 97.42% |
| 30.24 | 51,200 | 2,623 / 2,673 | 98.13% |
| 33.43 | 64,000 | 3,361 / 3,411 | 98.53% |
| 36.56 | 76,800 | 4,110 / 4,163 | 98.73% |
| 39.63 | 89,600 | 4,868 / 4,922 | 98.90% |
| 42.25 | 100,352 | 5,531 / 5,587 | 99.00% |

图中保留全部 196 批，表中选取 14 个节点。末批的 99.00% 是四舍五入后的训练累计值。单独比较固定战斗起点时，G0 和最后的模型都赢下 32 / 32 场首战，在另外 9 个精英起点中分别赢下 2 场和 0 场。

[全部 196 批胜负计数](https://github.com/sgsss998/AI_THE_SPIRE/blob/16f581d3f3e9dc2180053ffc7a98a3a2762dff5b/learning.csv) · [固定起点对照](https://github.com/sgsss998/AI_THE_SPIRE/blob/16f581d3f3e9dc2180053ffc7a98a3a2762dff5b/validation.csv)
