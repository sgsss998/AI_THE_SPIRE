> **[静默猎手 A20 最新研发进度与分项证据](PROGRESS.md)** · 同分支持续更新。下方保留原校准记录。

# 静默猎手 A20 校准进展 · 2026-12-07

## 12 月 7 日 · R7 第二轮实测交付

正式验收已读取模型实际收到的 S、合法 A 以及选牌的最终对象。同一本地命令八项对照通过预期判定。116/6 的顶牌故意传错时准确报错，153/3 的第二张打击故意错派到第一张时准确报错，恢复正常后均通过。原版两场选牌替代分支已实做，Dot 已独立复算原版答案。模型实收和故障证据已交 Dot 签收。

后台预演在 116 步历史局首战比较了两种走法，两份模拟独立运行。历史实际执行的防御动作，操作后十项状态吻合。陌生局的现场事前预演待实测。六局开发动作证据为 **1,214/1,230**，待核 16 项，正式 **0/100**。[第二轮报告](round2/REPORT.md)


## 12 月 7 日 · 当前策略与下一轮分工

原版每局只走一次。后台模拟搜索属于核心开发方向。模型可直接使用真机稳定取得或可靠推算的隐藏信息。暗牌按真实的牌面、位置与时点验收。同名牌按实际执行对象验收。Dot 已复核第一轮发布的对照片段。本轮先接正式验收入口，再补六局的 16 个待核决策，同时开发最小战斗预演。当前开发动作证据 1,214/1,230，正式 0/100。[项目总策略](../../PROJECT_STRATEGY.md) · [本地与 Dot 分工](ROUND2_PLAN.md) · [Dot 回执](https://github.com/sgsss998/laoming-task-os/issues/23#issuecomment-7471998124)

## 12 月 7 日 · 第一轮已交 Astra 验收

候选 `7973a41e` 的实际 Gym 输出存在四组玩家不可见信息的反例。内部随机状态、未公开堆顶、符文圆顶隐藏敌招、配对游戏未翻格。这四组的合法动作与对象保持一致。原版比较器的 116 步重放核对了 2,301 组状态读数，当前只核对已有字段。冻结前需要明确正式验收实际读取的玩家视角。

六局开发样本 **1,214/1,230 步动作证据齐全，16 步待核**。Dot 独立复算通过五段原版操作。首领箱走入第二幕后实按取消键，原版进入设置。候选源码与复现脚本已推开发分支。正式百局 **0/100**。[第一轮报告](visible-sa/ROUND1_REVIEW.md) · [待核决策](visible-sa/PENDING_DECISIONS.json) · [首领箱按键回执](visible-sa/BOSS_CHEST_BACK.json)

## 12 月 7 日 · 未打开宝箱的地图返回

第 9 层原版实测，未开宝箱时可以先看地图，再返回开同一只箱。旧候选漏了返回动作。新版 `7973a41e` 记住宝箱大小，回去仍开出 47 金、弹珠袋和蓝钥匙选项。试了连续往返、直接离开与过期动作拒绝。修复了训练接口在第 61 步误拦商店返回的旧问题，同一新版经训练接口走完 837 步胜路，以 31/66 血、74 金击败心脏。

五个原版死亡现场比较了等待前后的下一次操作。死怪的虚弱或中毒图标会随动画消失，下一步结果一致。保留了 10 条前后原始读数，并按实测标记动画阶段。两局旧回放遇到空货架时，一个写空列表，一个省略列表。校验商品都超出余额后统一处理，新取证原版完整重放了 243 和 334 步。

六局当前 **1,198/1,230 个决策证据齐全，剩 32 个**。其中普通战斗 16 个、地图 7 个、牌组选牌 5 个。正式冻结百局仍为 **0/100**。

## 12 月 7 日 · 战斗选牌的药水目标和牌实例

同一个第 5 层场景，原版和当前候选分别在选牌前、选牌后把恐惧药水投向两只怪物，共四条分支。确认弃牌后，只有选中的怪获得 3 层易伤。旧验收标出的两处多余动作均已核实并修正。两张同名打击分别实点换选，候选跟随原牌实例。原版在选中牌的动画落定后实点撤选，牌回到手牌末尾，候选结果一致。

六局补齐全部 12 个待证的战斗选牌决策。候选 `2f3a64cc`，当前 **1,190/1,230 步动作证据齐全，剩 40 步**。其中普通战斗 18 步、地图 7 步、牌组选牌 5 步。正式冻结百局 **0/100**。

现有 10 条状态读数差异都涉及死亡后的怪物。第 4 层一条原版分支实测，等两秒后死去虱虫的虚弱消失，手牌和动作不变，再按结束回合的结果与立即按一致。其余死亡状态差异继续逐条核对。

## 12 月 7 日 · 已结束房间的地图返回

八条原版分支核对了领空的宝箱、实验室奖励、营火、转盘、祭坛和金雕像。返回后再打开地图，线路和角色资产一致。祭坛与金雕像还实际在原版丢掉槽位 0 的药水，再离开。候选直接在地图丢同一槽位，结果一致。两处此前报告的动作差异属于界面确认。

仍有商品的第 2 层商店补齐了地图上的丢药证据。第二幕入口核对了五条路线和药栏。六局 1,230 步补齐 13 个地图和 2 个事件决策。候选 `2f3a64cc`，当前 **1,178/1,230 步动作证据齐全，剩 52 步**。地图剩 7 步，普通战斗 18 步，战斗选牌 12 步。已有 10 条状态读数差异和 2 条选牌动作差异待处理。正式冻结百局 **0/100**。

Dot 独立复核了商店。回读原版发现，39 金的背刺位置与价签相同，先买输入为 `choose 1`，先买七彩棱镜再买则为 `choose 0`。两次都核到了购入牌实例。液态铜在店内不能喝，丢掉它后另一瓶毒药仍在槽位 1。 [Dot 原复核](https://github.com/sgsss998/laoming-task-os/issues/23#issuecomment-7465622738)

## 12 月 7 日 · 地图返回商店

原版在第 3、4 层打开地图、返回、重新进店，两家货架分别有 13、14 项。候选返回后，逐项核对货品、价签和药水槽，两家都保持 22 金，当前只能丢药或离店。用该规则复核六局，补齐 3 个旧地图决策。

候选仍为 `2f3a64cc`。六局共 1,230 步，既有差异清单一致。**1,163/1,230 步动作证据齐全，67 步待补**，其中地图 20 步、普通战斗 18 步、战斗选牌 12 步。正式冻结百局仍为 **0/100**。

## 12 月 7 日 · 奖励领取的槽位和结算

六局原版重新核对，新增 20 个战后奖励决策和 1 个 Boss 选牌决策的完整动作证据。覆盖活动送药、宝箱、追回失窃金币、首领战和召唤铃铛。

原版和候选都实跑了先领第二瓶药水，药栏依次为仪式药水、无色药水。宝箱实选蓝钥匙后，关联遗物同时消失，金币和牌组保持原样。原版的蓝钥匙标记等动画结束才出现，候选提前显示，最后的钥匙和地图路线一致。铃铛按原顺序的三次领取已核对，另一顺序的原版分支复跑超时，待补。

候选仍为 `2f3a64cc`。六局均自然结束，既有差异清单一致。累计 **1,160/1,230 步动作证据齐全，70 步待补**。剩余较多的是地图 23 步、普通战斗 18 步、战斗选牌 12 步。正式冻结百局仍为 **0/100**。

## 12 月 7 日 · 商店逐项核对

原版同一家店有 53 金和 56 金的两瓶力量药水。分别实买后，扣款和剩在货架上的另一瓶均与候选一致。75 金删牌也按牌组位置核对，确认后只移除第 4 张打击。药栏满时点 83 金的混沌药水，原版与候选都保留原金币、药栏和商品。丢掉槽位 1 的药水再买，余额从 110 金降到 27 金，混沌药水进入槽位 1。

原版在刚到商店和从货架退出后实按地图快捷键，继续箭头隐藏时也能打开同一张地图。两次核对了后续线路和角色资产。

同一候选 `2f3a64cc` 重放六局原版的 1,230 步，既有实质差异清单一致。新增 34 个决策的动作证据，店门 16、货架 17、地图 1。当前 **1,139/1,230 步证据齐全，91 步待补**。837 步心脏胜路再次走通。正式冻结百局仍为 **0/100**。

## 12 月 7 日 · 营火、事件和首领入口

营火的休息、锻造和回忆按原版真正可用的按钮逐项绑定。原版第 6 层实按回忆，拿到红钥匙，保持 50 血和 52 金。候选在同一位置实跑了回忆路线，钥匙、资产和地图后续节点均一致。

原版实测两条路径，地图上丢迅捷药水，或先返回空奖励页再丢。打开地图后，两条路径的线路、血量、金币和牌组一致。废料软泥事件最后的离开按钮也重复实按过，只重新打开同一张地图。第一幕首领入口按实际进入的首领身份核实。

六局原版 1,230 步再次回归，既有异常清单一致。新补齐营火 24 步、事件 23 步、地图 12 步。最新版仍为 `2f3a64cc`，**1,105/1,230 步的动作证据齐全，125 步待补**。已知 837 步心脏胜路再次走通。正式冻结百局仍为 **0/100**。

## 12 月 7 日 · 地图返回、商店货架与领奖

原版第 2 层实测，商店里剩 61 金。打开地图再返回，仍能进店并花 56 金买闪躲翻滚，最后剩 5 金、牌组多 1 张。新版 `2f3a64cc` 恢复返回动作并记住已看过的 13 项货架记录。复测还验证了购买后再返回、地图丢药后仍可返回，以及选下一房间后清除旧店记忆。

第 1 层原版实测，未领取的迅捷药水也可以从地图返回后领取。新版已复现。空战斗奖励、已完成休息的营火、金雕像事件最后的离开页，原版均实按了返回和重开，线路和角色资产保持一致。

六局开发样本全部重放，共 **1,230 步**。确认的四处商店返回缺失已修复。已知心脏路线的 837 步也走通，第 61 步新增商店记忆与返回，后续动作和终点一致。当前 **1,046 步的动作证据齐全，184 步待补**。其中 262 步来自同种子独立重跑的原版证据。正式冻结百局仍为 **0/100**。

## 12 月 7 日 · 转盘领奖、结束回合和动作取证

新开一局原版，空种子由游戏生成，116 步走到第 7 层阵亡。第 4 层第 59 步揭示了转盘时机错误，旧候选在原版点「奖品？」前就把腐朽加入牌组。新候选 `ad65f79d` 按开始、旋转、领奖和离开四步重放，领奖时才加入该牌。其后两次腐朽自动触发也按原版实例核对。整局 116 步和 2,301 组状态读数通过，95 步有完整动作证据。

原版实按确认，拖牌或瞄准会挡住结束回合快捷键。放下拖着的牌或右键退出瞄准后，游戏状态逐项不变，结束回合键恢复。录制器会验证并保留这段原版操作。新原版在第 114 步实际触发了这项处理，退出后的同一画面用于下一次出牌。

三局旧种子独立重跑，补齐 242 个历史决策。旧记录另新增 52 个普通领奖和选牌决策，撤回 4 个结束回合仍缺证的旧计数。最新候选复跑旧五局与此前一致，并完整重现 837 步心脏胜路。六局开发小样共 **1,230 步，963 步动作证据齐全，267 步待补**。正式冻结百局仍为 **0/100**。

## 12 月 7 日 · 修复普通奖励页返回

原版第 1 层有 16 金和一包牌尚未领。点继续打开地图，点返回仍能领这笔钱，实按金币从 99 增至 115。直接选下一房间则进入第 2 层，金币维持 99。选卡后退出并重开，原版仍展示同一组有序卡牌实例。五条定向原版分支已有记录。

旧候选打开地图后只提供选路，漏掉了返回。最新候选状态摘要 `278a0da7`，在 S 中保留已知未领奖励，在 A 中恢复地图返回。当前补丁覆盖第一幕普通战斗的金币或单包牌奖励，支持空药栏以及经过原版验证的两种药水场景。返回领钱、直接选路、重开原卡包和领空后的操作均已实跑。地图过期动作也已证实被拒绝。另在原版和候选实测两条分支：持有能量药水可返回原卡包，地图上丢掉槽位 0 的迅捷药水后也能返回，并打开同一包牌。

新候选把五局原版完整重放一遍，仍为 **1,114 步、21,313 组状态读数、578 个动作证据齐全的决策**。五局已有异常清单与上版一致。已知胜路的 837 步逐步状态与动作仍一致，于第 56 层击败心脏，31/66 血、74 金。当前为开发和小批校准，正式冻结百局计数 **0/100**。

## 12 月 7 日 · 第五局重放与结束回合自动结算

第五局从原版空种子开局，走完 243 步，在第 16 层自然阵亡。同版候选完整重放，4,750 组状态读数均一致，其中 173 个画面逐张核对抽牌堆。9 个结束回合产生的 11 次额外卡牌回调，经原版卡牌实例和候选结果核对，均为「疑虑」或「灼伤」的自动结算。

五局开发样本累计 **1,114 步、21,313 组状态读数**。在原版实按首张地图的返回和重新打开，两次的可选路线、牌组与资源一致，五局各补齐一个开局地图决策。取得完整原版动作证据的决策为 **578/1,114**，第五局为 **167/243**。正式冻结百局仍为 **0/100**。

## 12 月 7 日 · 补证升级取消和目标药水

第四局第 4 步升级预览的取消已在原版和候选上验证。原版按取消键退回原来的 12 个候选位置，13 张牌均保持原样，重新选择后可以确认。录制器已接入这个按键和卡牌实例回执。

第四局第 101 步重放原版前 100 步后，分别把恐惧药水投向两只活怪。确认弃牌后，只有选中的敌人获得 3 层易伤，两条分支与候选一致。另实测普通战斗的尸体，桥接命令可以耗掉药水，但原版的正常瞄准规则会排除该目标。

正式百局汇总已接入五批各 20 局的校验，逐局要求同一冻结版、原版自然终局和完整动作证据。专项分支属于开发取证，正式计数仍是 **0/100**。

## 12 月 7 日 · 四局原版重放与逐张牌序核对

同一候选走完四局随机空种子原版的 **871 步**，核对 **16,563 组状态读数**。第四局在第 7 层自然阵亡，153 步全部重放。新增原版牌序取证后，120 个画面的抽牌堆逐张顺序一致，119 次模型编码的牌顶一致。

#2651 的杂技弃牌和继续出牌都已在原版实按核实。修复后固定路线从第 467 步推进到 **576 步、第 33 层自然阵亡**。营火选牌时的药水分支仍缺完整动作证据。837 步心脏胜路的状态和动作摘要继续一致。

四局有 **407/871** 个决策取得完整动作证据。第四局的首个缺证在第 4 步的选牌取消，目标药水的可选对象仍是较大的证据缺口。正式冻结百局为 **0/100**。

## 12 月 7 日 · 三局原版重放和动作修复

三局留空种子启动的原版均自然阵亡，分别到第 16、6、18 层。同一候选走完全部 718 步，核对 13,394 组状态读数。第三局补齐战斗药水选卡和召唤铃铛的诅咒确认后，从首次只配对 86 步推进到 334 步全程重放。独立证据覆盖第三局 231 个战斗画面的出牌对象和结束回合，也能分清货架上同名、不同价的药水。

#2651 在原版实测了第 20、22、24、27 层击杀后仍可操作的四个场景。第 27 层菌兽死亡后，原版给玩家 2 层易伤，仍可以攻击活着的敌人。候选补齐该动作后，固定路线从第 317 步推进到第 27 层第 467 步。第 25 层营火部分药水操作和第 467 步打出杂技后的新停点仍待核验。#8979 原版已实按烟雾逃跑后丢药水并继续，修复后同种子走到第 7 层自然阵亡。合并候选保留 837 步心脏胜路。

三局共记录八处尸体状态读数差异，集中在死亡动画结束前。少数药水和特殊菜单动作还缺独立证据。正式冻结版百局进度仍为 0/100。

## 12 月 7 日 · 原版 S/A 小批验证

已用历史原版记录核验 120 次操作，其中 69 个决策画面的旧记录不足以证明完整合法动作。首战同一次出牌前后的 12 个和 10 个可用动作均核对一致，八种故意注入的错误全部被识别。837 步原版胜路重新核验，两条已有疑难路线的停点复现。正式百局仍待补齐原版动作证据及完成独立复核。


## 12 月 6 日 · 领奖、分裂和死亡后续

合并候选 `c8a42e58` 保留七局的原操作前缀。五个本轮目标局和已修的 #9266 均自然结束，途中动作及状态检查通过。#2651 仍在第 20 层第 317 步遇到死亡结算缺口。固定心脏路线同版跑完 837 步，第 56 层击败心脏。以下原版实测从受控现场开始，整局步数来自同种子、同打法的模拟器复跑。[同版七局](development_pairs/registered_reward_calibration_1206/targeted/c8a42e58bd8acb6d1e83d0b3d8f93f391120f094ca5cb7ed94d77671a0a25a66/TARGETED.json) · [837 步](development_pairs/registered_reward_calibration_1206/GYM_REPLAY.json)

| 对局 | 实测及修复 |
| --- | --- |
| #322 普通精英 | 歌唱碗会给现有奖励新增加 2 点最大生命的按钮。原版实点加血、领快斩、跳过再返回，12 个画面对上。旧第 303 步报错，新第 14 层第 336 步自然阵亡。[原版](development_pairs/registered_crown_bowl_claim/VERIFIED.json) |
| #419 燃烧精英 | 原版核对钥匙、金币、歌唱碗、三张候选牌、药水和剩余动作。5 条分支、37 个状态相符。旧第 178 步报错，新第 12 层第 240 步自然阵亡。[原版](development_pairs/registered_burning_elite_bowl/PAIRED.json) |
| #282 二次分裂 | 原版从史莱姆老大尚存活的现场开始实走，留牌后核对 7 个站位，其中四只存活者分别实际选中并击打。旧第 244 步动作全空，新第 16 层第 255 步自然阵亡。[原版站位与两端比对](development_pairs/registered_double_retain_split/PAIRED_282.json) |
| #334 真菌死亡后 | 原版实打刀刃之舞与两张不同的防御，也实按结束回合。旧路线只给结束回合，新版按原打法实际打出了两张防御，第 291 步正常阵亡，沿途无缺动作记录。[五条原版分支](development_pairs/registered_blade_spore_menu/PAIRED.json) |
| #9111 秘密技法后续 | 第 118 步后恢复原版的四个可用动作，逐项实测通过。模拟器沿用原策略跑到第 6 层第 154 步自然阵亡。[四个原版动作](development_pairs/registered_spent_fungus_inputs/VERIFIED.json) |

**等待动作的检查已补齐。** 旧入口把 #524 的部分落位与 #4970 的全部落位按逃跑时钟检查，两局均复现误判。新的回归入口使用当前版本的分场景校验，#524 和 #4970 分别跑到第 109、150 步自然阵亡，同时实跑两局梦魇动画、真实烟雾逃跑。故意传入没有发生变化的状态，五个样本均拒绝。记录保留每次等待实际处理的牌和前后状态。[五局正反验证](development_pairs/registered_contextual_wait_audit/VERIFIED.json)

**同版全量回归完成。** 367 个旧问题局中 **288 局全程通过**，比上一完整版本多 2 局，分别是 #9111 和上轮已定向修通的 #9266。原先通过的 286 局均通过。40 局仍中断，39 局能打完但途中可用操作待核。#322、#419、#282、#334 属于新种子开发样本。固定 704 局全部自然阵亡，0 局有检查问题，其中 11 局达到初始上限后续跑了共 270 步。全新一万局验收和正式训练仍待准入。[367 局逐局审计](development_pairs/registered_reward_calibration_1206/AUDIT_367.json) · [固定 704 局](development_pairs/registered_reward_calibration_1206/FIXED_704.json)

**Dot 已交回 Linux 定向复测。** 12 局有实跑回执，10 局自然阵亡且未检出异常。七个定向用例的动作、轨迹摘要和结局与本地同提交对上。五个等待专项的动作、结局和专项检查与已交接记录相符，状态哈希来自不同构建。#2651 仍卡在第 317 步，#8979 经过烟雾等待后仍有奖励页操作待核。[Linux 12 局结果](DOT_LINUX_A567AFB_2026-12-06.md)

## 12 月 4 日 · Dot 云端复测

**云端回执已对账，Linux 原始包待回读。** Dot 报告用 `84099bd` 跑完 81 个待修局，首奖 4 项、轮盘 2 个开局检查通过，81 局各跑两遍结果一致。与 Mac 相比，73 局走法和结果一致，8 局中途换了走法。两端汇总都还有 41 局接口中断、1 局执行报错、39 局能打到阵亡但中途有操作没核全。环境放行仍待这些问题修好并用新一万局验收。[Dot 云端原回执](https://github.com/sgsss998/laoming-task-os/issues/23#issuecomment-7385011830)

**本地把 81 份 Mac 原始轨迹逐份核过。** 8 处分岔的 Mac 动作和步号都能查到，按 Dot 报告的步数加总得到 20,934 次操作。重新执行了 8 条 Mac 路线，留下 2,988 个逐步状态和可用动作记录，两端各自选择的动作在对应的 Mac 画面都合法。Linux 原始包暂未在本地回读。下一步固定同一串动作比两端状态和按钮。28 局的第一个问题发生在怪物死亡之后，优先查梦魇选牌 #9266、史莱姆击杀后续 #2651、秘密技法结算 #9111。[核对结果与 28 局清单](dot_20261204/VERIFIED_MAC.json) · [8 局 Mac 逐步记录](dot_20261204/MAC_FRAMES.json) · [原版复现交接](https://github.com/sgsss998/laoming-task-os/issues/23#issuecomment-7383035003)

**8 个分岔的两种动作都在 Mac 上实际执行。** 每局从同一个画面分别执行 Mac 与 Linux 当时选的动作，八局的下一帧都出现状态或可用操作差异。已把逐步记录和重放工具交给 Dot，请它验证 Linux 执行同一个动作时是否也得到相同状态。[两种出法的结果](dot_20261204/MAC_ALTERNATIVE_ACTIONS.json) · [给 Dot 的任务单](https://github.com/sgsss998/laoming-task-os/issues/23#issuecomment-7399254402)

### 三个优先原版停点

- **#9266，梦魇选牌。** 12 条原版分支比对了 42 次操作。四张手牌都能分别选，包括两张同名打击，换选和撤销也能正常操作。原版红虱子死后，毒和尸体爆炸状态已清掉。旧训练接口在第 66 次操作把选牌按钮全盖掉。修正后沿原操作跑过第 66 步，第 116 步在第 4 层正常阵亡，中途检查通过。[12 条原版对照](development_pairs/registered_louse_nightmare/PAIRED.json) · [合并候选版定向复跑](development_pairs/registered_dot81_three_fixes/TARGETED.json)
- **#2651，史莱姆击杀后续。** 修复了第 95 步击杀一只史莱姆后其他操作消失，以及第 166 步给活怪施加虚弱后操作再次消失。新版用原策略从第 10 层走到了第二幕第 20 层第 317 步，比旧版多 222 步。新停点是杀掉三只飞鸟中的第三只后，接口缺少后续操作。[击杀原版对照](development_pairs/registered_acid_horn_followup/VERIFIED.json) · [虚弱原版对照与新停点](development_pairs/registered_acid_horn_weak/VERIFIED.json)
- **#9111，秘密技法。** 本地在原版复核五张可选牌。选牌后，「扼杀」击杀一只真菌兽，原版仍可结束回合，旧接口漏掉了这个动作。新候选版恢复了五个分支结算后的结束回合，沿原打法执行了第 117 步。下一回合，模拟器还保留死怪身上的两项状态，已记录为新的停点。[五个原版选项](development_pairs/registered_secret_fungus/RESULT.json) · [新接口逐项对照](development_pairs/registered_secret_fungus/INTERFACE_CHECK.json) · [第 117 步后续](development_pairs/registered_secret_fungus/RECHECK.json)

三项修正已合进同一候选版 `2d0631ae`，三局都保住了原动作前缀，固定心脏路线仍走完 837 步。367 局全量结果沿用上一轮已审核记录，本轮新增修复以三局的定向复跑为准。[三局定向复跑](development_pairs/registered_dot81_three_fixes/TARGETED.json) · [同版心脏路线](development_pairs/registered_dot81_three_fixes/GYM_REPLAY.json)

**原版第 30 局补齐了验证。** 第 12 步实际确认的是第一张防御。旧对照程序认错了另一张同名打击的位置。修正比对后，原版的逐张选、换牌、撤回共七条分支均对齐。最后一回合的「疑虑」也实测了阵亡和存活两种结果，两边一致。全局核对 119 个输入、2,303 组字段。[第 30 局完整验证](development_pairs/registered_round30_nightmare/WHOLE_ORIGINAL.json)

**原版第 31 局打到了第二幕第 20 层。** 用原来生成的种子重放 330 个相同指令后，从第 331 步改为选满星盘的三张不同卡，原版第 408 步阵亡。模拟器执行到第 333 步，第 334 步未接上宝箱页的继续操作。更早还有第 47 步小史莱姆临死时的毒状态差异。原始留空种子的记录和指定种子的续测都有存档。[原版续测](development_pairs/registered_round31_astrolabe/VERIFIED.json) · [模拟器对照](development_pairs/registered_round31_astrolabe/COMPARISON31.json)

## 12 月 2 日晚至 3 日晨

**367 个旧问题局，昨晚第一版 60 局通过，今早同一批 286 局通过。** 逐局核对种子和打法，净增 226 局，最早通过的 60 局都保住了。最终版 `93793fab` 还剩 81 局。其中 42 局走不下去，39 局能打到阵亡，但途中有玩家能选、模型还没核全的操作。重点集中在怪物死亡或离场、战后领奖和商店。286 局里，267 局沿原来的操作走到旧问题位置，19 局更早换了走法。这里的通过率只衡量这批已知问题局。[起点 60 局](development_pairs/registered_unified_candidate/AUDIT_367.json) · [中间版 282 局](development_pairs/registered_book_and_event_transforms/AUDIT_367.json) · [今早 286 局逐项复核](development_pairs/registered_wing_and_split/AUDIT_367.json)

**固定 704 局在同一版全部自然阵亡，途中没有记录到缺操作。** 其中 11 局到了脚本原设的步数上限，沿同一路线继续走了合计 270 步才到结局。已知心脏胜路也按记录重放了全部 837 步，第 56 层获胜。两批结果回答的是环境能否走通。模型在新种子上的自主胜率仍待训练后实测。[704 局及续跑结果](development_pairs/registered_wing_and_split/FIXED_704.json) · [心脏路线](development_pairs/registered_wing_and_split/GYM_REPLAY.json)

**最近在原版留空种子新开了 10 局（第 22 至 31 局）。** 其中 9 局自然阵亡，合计核对 1,434 次输入、26,843 组字段，九局最后的楼层、血量、金币和输赢全部对上。途中分版本看，第 22 至 27 局在统一版上 4 局全程相符，其余 2 局在后续专项修正版逐步通过。第 28 局在另一开发版上 118 步全对。第 29 局最后一击时哨卫的意图和伤害显示有差异。第 30 局第 12 步，玩家实际确认的是一张「防御」。逐张比对可改选的牌时，旧对照程序没对准第二张同名「打击」的位置，这条差异正在用原版逐张复核。第 31 局打过第一幕 Boss，到第 17 层还有 32 血，选星盘时脚本重复选中又取消同一张牌，录制停止。这局单独登记为未完成。[第 31 局最后两步](development_pairs/registered_emerald_comparison/PARTIAL_RANDOM31.json) · [六局同版结果](development_pairs/registered_wing_and_split/SIX_ORIGINALS.json) · [第 23 局修正版](development_pairs/registered_slime_corpse_animation/originals/23.json) · [第 27 局修正版](development_pairs/registered_slime_corpse_animation/originals/27.json) · [第 28 局](development_pairs/registered_combat_timing_and_retain/originals/28.json) · [第 29 局](development_pairs/registered_combat_timing_and_retain/originals/29.json) · [第 30 局](development_pairs/registered_combat_timing_and_retain/originals/30.json)

**Dot 已交回 Linux 实跑结果。** 分三个构建核对固定 704 局，704 局与各自对应的 Mac 记录相符。旧问题 367 局中，299 局的云端结果和对照记录相符，68 局不同，待逐个判断是打法选择不同，还是游戏环境不同。Dot 还在已发布新版独立重放原版第 22、24、25 局，661 个操作位置的页面、楼层和可用动作均相符。[云端结项回执](https://github.com/sgsss998/laoming-task-os/issues/23#issuecomment-7361489017) · [三局逐步回执](https://github.com/sgsss998/laoming-task-os/issues/23#issuecomment-7361046269)

**下一步先修影响玩家决策的漏洞。** 优先让模型在怪物死亡后继续出牌、能指定同名牌、能拿齐奖励。修好后在同一版重跑问题局和原版记录，再冻结版本，用全新一万局验收。当前仍在校准 S、A 和模拟器，大规模强化学习尚未开始。

### 12 月 3 日补充复核

原版四间商店的多莉之镜，共有 87 个可以点击的牌组位置。逐张复制后，目标牌、复制品、升级次数、扣款以及随机数都与对应测试结果相符。还原了两类容易算错的效果：带熔火之蛋时，4 张攻击牌的复制品自动升级；带黑石护符时，两次复制诅咒都增加了 6 点当前和最大生命。另测 3 次在选牌时丢药，原来的选项和复制结果都保住了。这是镜子场景的专项验证。[87 张牌与 3 次丢药的记录](development_pairs/registered_mirror_word_rule/CARD_RESULTS.json)

## 12 月 3 日更新

**同一个开发版本重放了第 22 至 27 局。** 六局种子都由原版游戏开局时生成，模拟器跟随原版的 1,078 次输入，六局都走到了同一层阵亡，最终血量和金币一致。合计 20,146 组字段检查。第 22、24、25、26 局在已测字段和动作上全程相符。第 23 局有 4 条待核，第 27 局有 6 条，涉及死亡敌人的状态与等待动作。版本 `93793fab`，S 有 3,657 个值，A 有 224 个编号。[六局逐项结果与原始记录指纹](development_pairs/registered_wing_and_split/SIX_ORIGINALS.json)

**第 25 局补上了原版能做的选择。** 离开金色神翼前，玩家可以喝下熵之酿、扔掉两瓶药中的任一瓶，或直接离开。喝下熵之酿后，两边同样得到攻击药水，精灵仍在原槽位。这一局现在从开局到第 16 层阵亡，329 次输入、6,278 组字段检查全程相符。[四个原版分支](development_pairs/registered_golden_wing_leave/REPORT.md) · [整局结果](development_pairs/registered_wing_and_split/originals/25.json)

**三个史莱姆旧卡点在公共训练接口上走到了自然阵亡。** 第 3962、4704、6545 局分别走了 401、539、227 步。其中第 4704 局在第 33 层阵亡，上版在第 303 步卡住。另有两局越过原停点后，在第 201 步和 347 步遇到后续缺项。固定心脏路线在同版走完 837 步。全量复测仍在运行，最近完成的 367 局结果为 264 局全程通过。[史莱姆实物对照](development_pairs/registered_split_skill_discard/AUDIT.json) · [固定心脏路线](development_pairs/registered_wing_and_split/GYM_REPLAY.json) · [367 局已完成批次](development_pairs/registered_courier_and_combat_rewards/AUDIT_367.json)

**第 22、23 局补做了改变操作的实测。** 第 22 局对照哨卫同一击打死玩家和玩家多 4 血存活，原版两条分支调用敌人随机数的次数相差一次。第 23 局从同一场战斗重开 11 个分支，分别选中弃牌堆里的 11 张牌。每次都核对了实际进入手牌的牌和费用，包括多张同名牌。[哨卫致死与存活](development_pairs/registered_round22_sentries/VERIFIED.json) · [11 个弃牌选择](development_pairs/registered_round23_liquid/VERIFIED.json)

在单项修正版上，第 23 局剩余的四条差异也已清零。复打原版并故意改变出牌速度后，可以同时复现“牌已经落进弃牌堆、尸体的毒仍在”和“尸体的毒已经消失”。第 22 局还测了选牌时喝下第二瓶药，原版和模拟器都先选中后空翻，再给出预谋、秘密技法和致盲。第 25 局改换攻击目标后，仍存活的真菌保留了虚弱和孢子。[第 23 局单项修正版](development_pairs/registered_round23_corpse_clock/PUBLISH.json) · [两瓶药的顺序](development_pairs/registered_round22_offer/VERIFIED.json) · [真菌的三个原版分支](development_pairs/registered_round25_fungus/VERIFIED.json)

**商人的一句话会改变后续补货。** 保持同一物品、价格、付款和选牌，单独改变决定商人台词的随机数。五句英文台词在精简特效下分别多用 1、0、2、0、0 次随机数。两遍原版实验均复现；用这条规则还能从付款前算出另外 8 次原版实验在拿牌后的随机数。这里记录游戏语言和特效设置，便于复现。[10 次对照和 8 次独立复核](development_pairs/registered_mirror_word_rule/VERIFIED.json)

**新开两局原版随机游戏，模拟器都跟到了死亡。** 第 24 局共 77 次操作，1,301 组检查全部相符，双方第 7 层阵亡，剩 29 金。第 25 局共 329 次操作，双方第 16 层阵亡，剩 108 金。第 25 局的 6,278 组检查仍发现两处需要处理的局面。第 232 步选择离开金色神翼后，原版还停在可以操作药水的页面。第 263 步起，已经死亡的真菌身上的能力显示也有差异。[第 24 局逐步结果](development_pairs/registered_book_and_event_transforms/originals/24.json) · [第 25 局逐步结果](development_pairs/registered_book_and_event_transforms/originals/25.json)

**第 23 局已经从 117 次实操推进到全部 132 次。** 原版和模拟器均在轮盘领奖时才扣 9 血，之后喝液态记忆时，可以在弃牌堆里选中指定的那张牌。双方第 7 层阵亡，均为 0/66 血、66 金。2,452 组检查仍有 4 条待核，涉及已死亡敌人的状态和一个额外的等待动作。第 22 局另用 8 个原版分支核对“预谋”选牌，两张同名打击分别被送到了牌堆底。[第 23 局整局](development_pairs/registered_turns_and_wheel/originals/23.json) · [轮盘原版分支](development_pairs/registered_wheel_damage_timing/RESULT.json) · [第 22 局选牌对照](development_pairs/registered_forethought_reselection/PAIRED.json)

**7 个因怪物死亡而卡住的历史局，都已越过原停点。** 原版逐局从怪物活着时打起，在下一回合核对敌人、手牌实体、资源、随机数和可选动作。7 个目标局面全部相符，另有 23 个较早的局面还差尸体能力图标。修正后，原策略在其中 1 局走到自然阵亡，其余 6 局遇到下一处问题。整合后的公共训练接口也重跑了 837 步的固定心脏路线。[7 局逐项记录](development_pairs/registered_retired_turns/AUDIT.json) · [原版真菌在出牌、选牌、确认时的计时](development_pairs/registered_round22_fungus/VERIFIED.json) · [固定心脏路线](development_pairs/registered_turns_and_wheel/GYM_REPLAY.json)

**查明了一个同种子也会改变后续商店的原因。** 在 4 个原版商店重复付款、复制同一张牌，正常特效下每组两次消耗的随机数都不同。把这两种结果分别交给同一间原版商店，购买同一张牌，4 组都补出了不同的牌。切换游戏自带的精简特效后，4 组都补出了相同的牌。共 48 次原版定点实测，其中 8 次从付款连续追踪到拿牌。[实验数字和逐项证据](development_pairs/registered_mirror_presentation/REPORT.md)

**367 个旧问题局，同版全程通过 264 局，上次为 248 局。** 原先通过的 248 局全部保住。新增 16 局沿上版操作都实际走到了旧问题位置，随后自然结束。剩余 103 局中，62 局中断，41 局虽走到结局，途中仍有不完整的动作。仍有 35 局的第一个问题出现在一只怪物死亡后。固定的另一批 704 局在同一版全部自然阵亡，11 局在原步数上限后又走了合计 270 步。当前仍在环境校准阶段，冻结新万局和模型训练尚待放行。[367 局独立复核](development_pairs/registered_courier_and_combat_rewards/AUDIT_367.json) · [16 局逐局比较旧操作](development_pairs/registered_courier_and_combat_rewards/GAIN_PATHS.json) · [固定 704 局](development_pairs/registered_courier_and_combat_rewards/FIXED_704.json)

**又开了两局原版随机游戏。** 第 22 局的 255 次输入都能在模拟器执行，双方第 14 层阵亡，0/66 血、29 金。第 164 步首次观察到差异，原版死亡真菌的能力已经清空，模拟器仍显示力量和孢子。第 23 局原版打到第 132 步、第 7 层阵亡，当前模拟器核对到第 118 步。第 47 步转盘停下时，原版仍有 40 血，等玩家点开奖品才扣到 31 血。模拟器提前扣了这 9 血。第 118 步的抽牌堆选牌尚未接上。两局均由游戏留空种子开局。[第 22 局逐步结果](development_pairs/registered_courier_and_combat_rewards/originals/22.json) · [第 23 局逐步结果](development_pairs/registered_courier_and_combat_rewards/originals/23.json)

**新一批修复已进同一候选版。** 四个史莱姆弃牌问题在五条原版分支核对了 98 个画面。星盘、药贩和复制神社保留逐张牌的物理位置，图书馆核对了同一局 20 个选项。上一候选版 11 个定向样本中，8 局全程通过，另外 3 局留下更晚的异常。加入药贩、神社和图书馆后，已知心脏路线 837 步再度走通。新版本正在重跑 367 局及 704 局。[史莱姆弃牌](development_pairs/registered_split_discard/REPORT.md) · [星盘](development_pairs/registered_nine_permanent_origins/PUBLISH_ASTRO.json) · [药贩](development_pairs/registered_nine_permanent_origins/PUBLISH_AUGMENT.json) · [复制神社](development_pairs/registered_nine_permanent_origins/PUBLISH_DUPLICATE.json) · [图书馆](development_pairs/registered_city_library_choices/REPORT.md) · [11 局定向复测](development_pairs/registered_permanent_choices_and_shops/FOCUSED_ELEVEN.json) · [新候选版的心脏路线](development_pairs/registered_book_and_event_transforms/GYM_REPLAY.json)

**同一候选版复核第 18、19、20、21 局，803 个原版输入全部执行，14,743 组状态检查。** 每个输入的状态差异、可用操作、结局与分别经过原版对照的记录逐项相同。第 18 局的最后 15 处原始状态差异已修复。额外的“等待”操作能在原版通过停手重现。另行把最后一回合开始时的 1 血改成 15 血，原版和模型都在受击后剩 8 血，仍能继续打。第 19 局原版守护者临死一击的攻击图标和指令接口给出的下一招伤害各自保留。同期已知心脏路线仍是 837/837。独立模型的新种子训练胜率仍待验收与训练。[四局逐项对照](development_pairs/registered_slime_and_purge_effects/ORIGINAL_PROOFS.json) · [第 18 局原件与范围](development_pairs/registered_split_slime_terminal/REPORT.md) · [第 20 局](development_pairs/registered_mushroom_fruit/REPORT.md) · [第 21 局](development_pairs/registered_round21_wake/REPORT.md)

**商店里，选同名牌和药水到账的时机都能实际验证。** 瓶装闪电的五张防御逐张选对；瓶装火焰的五张打击、两张不同升级状态的匕首投掷也逐张选对。在删牌窗口喝熵之酿，原版先显示两个空药栏，下一次更新两瓶一起到账。快选、等待、取消、确认、分别丢弃都已核对。固定问题局 #1004 和 #2859 在组合版上已分别自然走完 210 步和 133 步。组合版定向复测的 10 局中，9 局全程正常并自然阵亡，#5965 走到第 22 层出现下一处奖励差异。瓶装火焰与开心小花已完成单项校准，待下一版合跑。[同版十局明细](development_pairs/registered_slime_and_purge_effects/FOCUSED_TEN.json)[商店三局与操作记录](development_pairs/registered_remaining_shops/REPORT.md)

**云端起步复核。** Dot 在 Linux 运行了同版 #493 和 #4925，两局都能复现 Mac 的操作和停点。另一个固定轮盘问题 #472 在 Linux 真实运行 182 步，第 10 层自然阵亡。跨平台整批仍在跑。[Linux 双局原始回执](https://github.com/sgsss998/laoming-task-os/issues/23#issuecomment-7358617571) · [轮盘局回执](https://github.com/sgsss998/laoming-task-os/issues/23#issuecomment-7358940029)

**新版已经执行第 18 局全部 290 个原版输入，双方都在第 16 层阵亡，0/66 血、77 金。** 史莱姆首领分裂后喝能力药水，原版亮出的三张牌和跳过现已逐个验证。仍有 15 处状态差异，集中在死亡动画后遗留的能力和最后一回合怪物的位置、意图。已知心脏路线在同一新版也再次跑完 837 步。367 个旧问题局和固定 704 局的这轮复测仍在进行。[四个药水选项](development_pairs/registered_split_boss_offer/RESULT.json) · [第 18 局逐项原件](development_pairs/registered_courier_and_combat_rewards/REPLAY18_slimes02.json.gz) · [心脏路线](development_pairs/registered_courier_and_combat_rewards/GYM_REPLAY.json)

**原版实测了出牌选项打开时能否喝药、丢药或等待。** 四个现场共做 40 个原版分支，比较 183 个状态，含 791 次不输入指令的游戏更新。第 19 个自然随机局另有一个会影响出牌判断的差异：匕首投掷击中虱子后，弃牌窗口内仍应显示蜷缩，等弃牌确认后才换成格挡。三只虱子均已分别用作原版目标。第 21 个留空种子的原版随机局也已归档。[四个现场](development_pairs/registered_battle_offer_belt/RESULT.json) · [虱子与守护者](development_pairs/registered_louse_dagger_turn/REPORT.md) · [第 21 局原始记录](development_pairs/registered_emerald_comparison/ARCHIVE_21.json)

**同一版重跑 367 个旧问题局，248 局全程正常，较上版多 23 局，原先通过的 225 局全部保住。** 剩下 119 局中，52 局会走到阵亡但中途漏过操作，67 局仍然中断。新增通过的 23 局中，21 局沿原操作走到旧问题位置，2 局提前换了走法。固定 704 局全部自然阵亡，其中 11 局在最初步数上限后继续到结局。第 4925 局买大锅的凭证曾把屏幕第几个按钮当成仓位，核对器现在分别验证实物位置、公开按钮、171 金扣款和五瓶药水。367 条原始轨迹均保持逐字节一致。[367 局逐项结果](development_pairs/registered_combat_and_merchant_gifts/AUDIT_367.json) · [704 局](development_pairs/registered_combat_and_merchant_gifts/FIXED_704.json) · [核对器修正前后的原始证据](development_pairs/registered_combat_and_merchant_gifts/VERIFIER_REPLAY.json)

**第 18 局原版同种子重录至第 16 层阵亡，共 290 步。** 原版三次独立对照确认翻牌结尾会自动进入“离开”。第 46 步没有漏掉可改变结果的选牌。12 处下回合额外抽两张的能力也逐一对上了原版能力种类和层数。本版走到 260/290，第一次实质差异是史莱姆分裂后喝能力药水，模型缺少三张牌和跳过操作。第 20 局由原版留空种子开局，131 步均可重放，双方第 7 层阵亡，0/71 血、146 金。第 24 步“不能抽牌”的标记仍有差异。[第 18 局完整原版](development_pairs/registered_match_recording/ARCHIVE18_slimes02.json) · [逐项核实](development_pairs/registered_match_recording/GROUNDED18.json) · [第 20 局](development_pairs/registered_combat_and_merchant_gifts/originals/20.json)

**商店里已经找到会改变补货结果的非种子随机因素。** 三组原版实测都出现了相同的复制牌操作和当下收益，却消耗不同次数的随机数。随后分别将实测值带入同一个原版商店，买同一张牌，三组都补出了不同的牌。另有 8 家信使商店的 17 个遗物购买位置和 5 次连续购买已完成原版对照，进入下版组合复测。[多利之镜与补货实验](development_pairs/registered_shop_acquisitions/MIRROR_REPORT.md) · [17 个位置及连续购买](development_pairs/registered_courier_relic_stock/REPORT.md)

**新随机局揭出了两处全程回放才看得到的问题。** 第 18 局的真机种子是 2216956353112528563。首录在第 2 层翻牌事件第 39 步被录制器停止。同种子重开，前 39 步的指令和对照字段均一致。继续到第 16 层第 286 步，史莱姆分裂，敌人表含 3 个活体和 4 个已经离场的对象。角色尚余 1 血，旧采集器只接受 6 行。第 19 局由真机独立随机开种，运行 265 步，在第 16 层阵亡。模拟器也重放了全部 265 步，4,892 组字段核对中，第 151 步首次不同，弃牌期间少显示了第一只虱子的 10 层蜷缩。[第 18 局首次记录](development_pairs/registered_match_recording/ARCHIVE18_recording.json) · [第 18 局同种子重录](development_pairs/registered_match_recording/ARCHIVE18_match01.json) · [第 19 局逐步结果](development_pairs/registered_combat_and_merchant_gifts/originals/19.json)

**浑天仪商店的 20 个可选位置全部实际领取过。** 原版与模拟器逐一核对了牌名、等级、牌组、金币和剩余四份奖励。15 个带陶瓷小鱼的选项均加 9 金。[20 次领牌结果](development_pairs/registered_shop_acquisitions/ORRERY_ALL_CLAIMS.json)

**补回真菌死后的三张可出牌，第 17 局原版已完整对齐。** 新组合版逐步走完 120/120 次输入，2,373 组字段一致，最终双方第 4 层阵亡，0/66 血、143 金。另从头分别打出两张同名防御，确认进入弃牌堆的是不同实体。此前第 16 局的 78 步和已知心脏路线的 837 步在这个版本上也全程一致。[第 17 局原版和分叉](development_pairs/registered_spore_live_menu/REPORT.md) · [新组合版逐步核验](development_pairs/registered_combat_and_merchant_gifts/originals/17.json) · [心脏路线](development_pairs/registered_combat_and_merchant_gifts/GYM_REPLAY.json)

**已定位上版三个回退的共同原因。** 窒息击杀带格挡的虱子时，两段代码先后处理了同一次格挡清除。修正版在三个旧种子中恢复到第 3、6、6 层自然阵亡，同时保住另外 6 个通用死亡用例。另外 3 局核对了跨回合毒杀时，号角的抽牌与标本的毒素传递。[三个回退的逐版对照](development_pairs/registered_death_settlement_ownership/REPORT.md) · [跨回合结算](development_pairs/registered_turn_casualties/REPORT.md)

**商店浑天仪的十组奖励及两次实际领牌已对齐。** 第二幕商店首次重建时误用了第一幕升级概率。按原版第二幕 A20 的 12.5% 重新设定后，两边都能领取升级毒雾，陶瓷小鱼同时给 9 金。另有三个召唤铃宝箱分别在原版拿取、放弃，6 次实测做了 535 项比较。[浑天仪](development_pairs/registered_shop_acquisitions/ORRERY.md) · [召唤铃](development_pairs/registered_following_bell/REPORT.md)

**统一版逐局核验完成，367 局中有 225 局全程通过，上版为 189 局。** 新增 39 局通过，3 个原已通过的种子在死亡结算时报错，净增 36 局。225 局中有 210 局保留了到旧问题点的操作前缀，15 局更早改变了路线。剩余 142 局包含 58 局自然阵亡但中途有缺项、84 局中断。固定 704 局全部自然阵亡，其中 11 局续走合计 270 步。该版仍处于开发测试。[逐案对账和回退清单](development_pairs/registered_rooms_and_boss_gifts/AUDIT_367.json) · [固定 704 局](development_pairs/registered_rooms_and_boss_gifts/FIXED_704.json) · [367 盘原始轨迹](development_pairs/registered_rooms_and_boss_gifts/cohort)

**10 个事件旧停点全部走过，9 局一路打到阵亡。** 大鱼与黏液世界做了 15 条原版分支，逐项核对 55 个现场和 38 个故意改错的反例。第 10 局走到第 357 步，随后遇到新的战后领奖问题。另有 3 场黑星精英的双遗物按正反两种顺序领取，6 次原版实测共 476 项比较一致。4 个直接击杀现场验证了尸体、号角和毒素传递，包括死去的大块头不会因玩家再打防御而加力量。[大鱼与黏液](development_pairs/registered_event_result_choices/RESULT.json) · [黑星双遗物](development_pairs/registered_repeat_black_star/REPORT.md) · [死亡后结算](development_pairs/registered_ordinary_lethal/REPORT.md)

**云端原件已取回核验。** 校验了 Linux 压缩包及包内四个文件，随后和提交 f47ff96 的本地回放逐字段对照。首奖 4 个动作前后的 5 个状态一致，整局 837 步一致，结局是第 56 层击败心脏，31/66 血、74 金。[云端原件回执](https://github.com/sgsss998/laoming-task-os/issues/23#issuecomment-7356535139)

**第 17 个原版随机局抓到了会改变打法的问题。** 静默猎手在第 4 层打到第 116 步时，真菌死亡后的原版仍可打两张防御和一张生存者，统一版 d28 的动作菜单漏掉三项。原版完成 120 次输入后阵亡，d28 只跟到 115 步。第四层的操作已保留，供后续版本逐步复测。[原版记录](development_pairs/registered_emerald_comparison/ORIGINAL_RANDOM17.tar.gz) · [首处差异](development_pairs/registered_rooms_and_boss_gifts/originals/17.json)

**四家商店实买药锅，逐瓶对齐。** 两边都能打开地图、返回、选中同一瓶药，剩下四瓶及其顺序一致。持添水时选中的药水消失，腰带仍为空。其中一家还走了另一个出口，返回商人后花 43 金买下精准。16 次故意改错记录的测试均检出差异。[四家店的原版与模拟器对照](development_pairs/registered_shop_acquisitions/CAULDRON.md)

**Linux 已用独立训练接口跑完已知心脏路线。** 在提交 `f47ff96` 的运行入口，Dot 用种子 991784430 从头执行了 837/837 个动作，首奖 4/4 一致。第 799 个输入边界到达第 56 层，击败心脏时还剩 31/66 血、74 金，状态与动作记录和本地参考一致。它证明这条路线可以跨平台重放。独立学习策略在新种子上的胜率仍待训练和实测。[Linux 回执及四个文件指纹](https://github.com/sgsss998/laoming-task-os/issues/23#issuecomment-7355848068)

**第 16 个原版随机种子全程逐步一致。** 游戏自行生成种子 10231490579234996408，78 次输入，第 2 层阵亡，双方均为 0/66 血、114 金。79 个连续状态的 1,571 次字段组比较没有发现差异。这局覆盖前两层。第 15 个随机种子打到第 16 层，258 次输入中唯一报告的数值差异是死亡画面上的守护者伤害字段。原版另加 4 点生命重复同一击，核实本招 36 伤害与下招减益的结算。两个随机样本均归入开发集。[第 16 局原始记录](development_pairs/registered_emerald_comparison/ORIGINAL_RANDOM16.tar.gz) · [逐步比较](development_pairs/registered_rooms_and_boss_gifts/originals/16.json) · [第 15 局的两个原版对照](development_pairs/registered_guardian_bash/REPORT.md)

**选牌和锻造的 17 个旧缺项都已走过。** 其中 15 局通过公开训练接口一直打到自然阵亡，2 局在后面遇到其他缺项。37 个原版操作分支与 35 个时序实验逐个配对。5 个战斗中有尸体时的选牌案例已验证选中、改选、撤回和确认，其中 4 局自然阵亡。另有 4 个领奖或营地案例做了原版分支对照。上述修复已进入统一版 `d28b6308`，正在重跑整批问题局和固定基准。这一版已走完整条 837 步心脏路线。[17 局结果](development_pairs/registered_permanent_picker_belt/RESULT.json) · [5 局战斗弃牌](development_pairs/registered_corpse_hand_selection/REPORT.md) · [铃铛](development_pairs/registered_boss_bell_gifts/REPORT.md) · [小屋](development_pairs/registered_sozu_house/REPORT.md) · [挖掘](development_pairs/registered_shovel_campfire/REPORT.md) · [统一版心脏路线](development_pairs/registered_rooms_and_boss_gifts/GYM_REPLAY.json)

**同一版本重跑全部 367 个旧问题局，189 局全程通过，比上一版多 47 局。** 上一版通过的 142 局全部保住。新增 47 局都按原操作走过原来的问题位置。189 局中有 8 个更早已通过的种子在抵达旧停点前改变了路线。余下 178 局中，74 局自然阵亡但中途仍有缺项，104 局中断。首个问题最多的是怪物死亡后菜单缺失（48 局），其次是战斗奖励（25 局）和商店（24 局）。同版固定 704 局全部自然阵亡，其中 11 局续跑了共 270 步。已知心脏路线在训练接口上走通 837 步。冻结版新万局仍待运行。[逐局独立复核](development_pairs/registered_reward_and_selection/AUDIT_367.json) · [367 条原始回放](development_pairs/registered_reward_and_selection/cohort) · [固定 704 局](development_pairs/registered_reward_and_selection/FIXED_704.json) · [心脏路线](development_pairs/registered_reward_and_selection/GYM_REPLAY.json)

**原版实测又定位了三个战斗问题。** 死虱身上的格挡应当归零，修复后 6 局走过原停点，4 局自然阵亡。瓶装旋风和绿钥匙可按两种顺序领取，均能选中同一张毒雾。石头日历提前结束战斗时，手里的悔恨不会继续扣血。三个商店还实买了日晷、会员卡和战纹，逐项核对原价、折扣、删牌费和升级的牌。这些是单项结果，正在下一统一版本验证。[死亡清格挡](development_pairs/registered_death_queue_families/REPORT.md) · [瓶装旋风](development_pairs/registered_burning_bottle/REPORT.md) · [石头日历](development_pairs/registered_calendar_jaw_loot/REPORT.md) · [三笔商店购买](development_pairs/registered_shop_acquisitions/REPORT.md)

云端首奖 4 个动作已第二次得到相同结果。完整路线第一次执行训练接口动作时缺少同版奖励定义，Linux 已补齐该文件重跑，本次把相同来源和文件校验补进运行入口。[云端原始回执](https://github.com/sgsss998/laoming-task-os/issues/23#issuecomment-7355435294)


**Linux 已复现首场战斗和领奖。** Dot 在 f47ff96 上实际走了 23 次输入，首奖四个动作 4/4 一致。金币由 99 变为 119，返回地图时双方均为 53/66 血、13 张牌。独立 837 步入口首试缺少 Gymnasium，云端补齐后正在重跑。[Dot 的实测回执](https://github.com/sgsss998/laoming-task-os/issues/23#issuecomment-7355255738)

**守护者最后一击已修正。** 原版第 14 个随机种子的 307 次操作在新版完整回放。同一回合分别以 3 血、7 血实测，两种结局的守护者能力都已对齐。原版对外数据同时带有本招伤害和下一招次数，原始差异保留，复核附上动作队列。11 个快递员商店里遗漏的 17 个无色牌购买动作也已打通，购买、扣款、补货物品和价格经过逐项实测，其中 3 家店菜单全部对齐，另外 8 家仍缺遗物选项。[守护者逐步对照](development_pairs/registered_guardian_terminal/REPORT.md) · [商店 17 次实买](development_pairs/registered_shop_frontiers/REPORT.md)

**32 个战斗选牌缺项全部修过原停点，30 局全程通过。** 涉及秘密技法、秘密武器、深谋远虑、战吼和梦魇。原版实际跑了 88 个分支、观察了 445 个决策点。32 局都保留了出错之前的原操作。余下两局后来分别停在配对事件和首领选牌。公开训练接口已能重放已知心脏路线 837 步。[选牌逐项复核](development_pairs/registered_selection_controls/RESULT.json) · [心脏路线](development_pairs/registered_reward_and_selection/GYM_REPLAY.json)

**史莱姆第二次分裂的 8 个旧停点，6 局沿原操作跨过。** 原版实际分别攻击了左边和右边的同名子体，核对扣血的是指定的一只。两个仍有问题的局面均有一只大史莱姆在分裂前已经死亡。另有两局贤者之石的首领领奖已对齐，相同操作在原版和模拟器分别领取 71 金和 76 金，均走到了第 17 层的首领宝箱。[第二次分裂](development_pairs/registered_child_split_lifecycle/REPORT.md) · [首领领奖](development_pairs/registered_stone_boss_loot/REPORT.md)

**又有 15 局跨过各自的第一个领奖停点。** 两局单遗物精英和五局歌唱碗奖励合计五局全程走到阵亡，两局在更晚的奖励页停下。八局冒险者事件中，五局走到阵亡，其中一局后来仍缺铁匠菜单动作，另三局在更晚处停下。三组分别做过 2、10、17 次原版房间对照。它们是单项试验，是否改善整批以合并复测为准。[单遗物精英](development_pairs/registered_single_elite_rewards/REPORT.md) · [歌唱碗](development_pairs/registered_bowl_enemy_rewards/REPORT.md) · [冒险者](development_pairs/registered_adventurer_rewards/REPORT.md)

Linux 已实际编译并加载第四幕，开始重放已知种子。首奖前又遇到星盘模块临时生成的源码路径问题。本次将生成器、输入及输出的校验加入云端运行入口。[Dot 工单及回执](https://github.com/sgsss998/laoming-task-os/issues/23)

**367 个旧问题局在同一版重跑，142 局全程通过，比上版多 16 局。** 上版通过的 126 局全部保住。其余 225 局中，105 局自然结束但途中仍有异常，120 局中断。两局报出的状态比较差异均保留在结果中。新增通过的 16 局都沿旧操作走到了原问题位置。另有 8 个原已通过的样本，本轮策略提前分岔，强制重放旧操作也在更早位置遇到了不可用动作，这 8 局仅计当前策略整局通过。相同版本下，固定 704 局全部自然阵亡，已知心脏路线 837 步通关。[367 局逐项核对](development_pairs/registered_chests_and_transforms/AUDIT_367.json) · [8 局旧操作对照](development_pairs/registered_chests_and_transforms/EARLIER_BRANCHES.json) · [704 局](development_pairs/registered_chests_and_transforms/FIXED_704.json) · [837 步](development_pairs/registered_chests_and_transforms/GYM_REPLAY.json)

**第 14 局原版随机种子走了 307 步，在第 16 层阵亡。** 原版和模拟器终局均为 0/66 血、106 金。第 106 步的死虱能力随原版死亡动画自行消失。第 307 步存在规则差异：守护者击杀猎手时，原版仍保留 4 层尖刺外壳，模拟器已提前换成 60 层模式转换。原版从开局重放相同的 306 步，再分别以 3 血和 7 血结束回合。3 血死亡时外壳保留，7 血时剩 1 血，外壳移除、模式转换生效。此前两局原版随机种子在这个版本复核了 428 步和 132 步，已核对的字段里没有剩余差异。[第 14 局原始记录](development_pairs/registered_emerald_comparison/ORIGINAL_RANDOM14.tar.gz) · [3 血原版](development_pairs/registered_guardian_terminal/RETAIL_plus0.json.gz) · [7 血原版](development_pairs/registered_guardian_terminal/RETAIL_plus4.json.gz) · [模拟器对照](development_pairs/registered_guardian_terminal/MODEL.json) · [第 12、13 局](development_pairs/registered_chests_and_transforms/ORIGINAL_PAIRS.json)

**地精之角的七个死亡停点已跨过。** 原版实际打了 23 次对照。击杀一只怪后，猎手会多 1 点能量并抽 1 张牌，其他敌人还活着时仍能出牌。移除遗物、或让怪物剩血，均不会触发。七局从头复测，一局自然阵亡，六局走到更晚的选牌或击杀。后续 367 局合并复测单独统计。[七局逐项记录](development_pairs/registered_death_lifecycle/REPORT.md)

云端在 GCC 14 上已通过第四幕前两个编译单元，又在搜索模块遇到相同的标准库声明缺失。云端已单独验证该编译单元补齐声明后可编译。本次将修正带回统一版本。[Dot 原始工单](https://github.com/sgsss998/laoming-task-os/issues/23)

**两类领奖页的 17 个原停点全部跨过。** 六局蘑菇事件全程走到阵亡。十一局黑星精英奖励另有七局全程走到阵亡，四局在更晚的位置遇到其他问题。两组共在原版实际操作 28 条领奖分支。原版从重建的房间开始验领奖，模拟器从原种子开局验整局。统一复测完成后再更新 367 局总数。[蘑菇事件的六局](development_pairs/registered_fungi_rewards/REPORT.md) · [黑星双遗物的十一局](development_pairs/registered_elite_generation/REPORT.md)

云端已补齐回放所需的 Python 依赖，下一次实际运行停在第四幕模块编译。本次给两个编译单元补齐 GCC 需要的标准库声明。云端首奖与整局数字以 Linux 下次实际运行结果为准。[云端任务与原始回执](https://github.com/sgsss998/laoming-task-os/issues/23)

**同版重跑 367 个旧问题局，126 局全程通过，107 局自然结束但有缺项，134 局仍会中断。** 新版 `bd6bf3a5` 保住了上一版通过的 96 局。新增 30 局里，29 局消除了中途缺项，1 局解除了中断。126 局都复现了第一次出错前的原始操作。固定 704 局全部自然阵亡，已知心脏路线 837 步完整通过。余下的 241 局中，最集中的首个停点是死亡后的衔接（52 局）和领奖页（47 局）。[367 局独立复核](development_pairs/registered_inventory_controls/AUDIT_367.json) · [固定 704 局](development_pairs/registered_inventory_controls/FIXED_704.json) · [心脏路线](development_pairs/registered_inventory_controls/GYM_REPLAY.json)

云端已在 Linux 完成 13/13 个基础接口和 2/2 个新版开局。运行整局时还缺训练接口导入的 `verify.lightspeed_adapter`。截至此条回执，首奖四项及 837 步整局仍等待云端实际运行。[Dot 运行记录](https://github.com/sgsss998/laoming-task-os/issues/23)

**三个单项已有原版证据。** 34 个战斗选牌用药旧局全部全程通过，共 7,812 次决策。七个诅咒钥匙宝箱均能开箱和领取，四局随后自然阵亡，三局遇到更晚的停点。七个永久变牌旧局均越过原停点，五局自然阵亡，另两局继续到第 27 层和第 26 层。三个单项已并入同一候选版 `4b2ae2e3`。统一统计以下一次完整 367 局复测为准。[选牌用药](development_pairs/registered_hand_bottle_rules/offer_brew/RESULT.json) · [诅咒钥匙](development_pairs/registered_cursed_chests/REPORT.md) · [两种变牌事件](development_pairs/registered_permanent_transforms/REPORT.md)

**原版新开了两局随机游戏，均逐步复现到自然阵亡。** 第 12 局走了 428 步，到第 16 层，双方均为 0/66 血、148 金。“又见面了”事件修复后，原版留在同一房间地图时仍禁止喝药，模拟器也按这个规则运行。死虱的虚弱自行消失、绿钥匙晚 19 帧点亮，均有原版停手与主动操作的双重对照。第 13 局走了 132 步，到第 7 层，双方均为 0/66 血、61 金。末击后盗贼已抽到下回合的烟雾弹，原版画面仍保留刚打出的 11 点攻击。用 1 和 2 点生命做对照，双方实际伤害、金币、毒和随机数均吻合。两个样本分别在各自登记的版本上完成原因核验。[第 12 局](development_pairs/registered_random12_boundaries/REPORT.md) · [第 13 局](development_pairs/registered_looter_terminal/REPORT.md)

复制神龛在两个旧停点共验证 47 个可选位置，原版另实点 6 条分支。第 4865 局全程通过，第 1504 局多前进 106 步，下一处停点在第 25 层的精英战。选牌用药进一步复测了 34 局，33 局越过原来的首个缺项，31 局全程通过。两项均已进入下一轮统一版本复测。[复制神龛](development_pairs/registered_duplicator/REPORT.md) · [选牌用药结果](development_pairs/registered_hand_bottle_rules/advanced/RESULT.json)

Linux 端已编译加载 15 个模块。在相同开局，3,118 个状态值和 193 个动作标记与参考记录逐项相同。首个战斗奖励页和完整 837 步的跨平台结果仍待回传。[Dot 的原始回执](https://github.com/sgsss998/laoming-task-os/issues/23#issuecomment-7352320015)

**三项修复合并后，旧问题局从 60 局全程通过增至 62 局。** 同一版 `ad82f850` 把 367 个问题局全部重跑两遍。162 局走到了结局但中途仍有缺项，143 局中断。原有那一局同时报出的规则差异已消失。固定 704 局全数自然阵亡，记录中的菜单缺项为零。定向心脏路线 837 步通过。[367 局独立复核](development_pairs/registered_joint_boundaries/AUDIT_367.json) · [704 局完整复核](development_pairs/registered_joint_boundaries/FIXED_704.json) · [心脏路线](development_pairs/registered_joint_boundaries/GYM_REPLAY.json)

**又开了一局真正随机的原版。** 静默猎手 A20 留空种子，游戏生成 `14884052790034469362`。原版从开局到第 13 层阵亡，共 199 次输入；模拟器复播至同一结局，两边均为 0/66 血、188 金。200 个连续状态共比较 3,585 次字段组。第 7 步起的 18 次名称差异，已由原版猎杀者的实际能力类和下回合抽牌记录核实。首个剩余差异在第 99 步，原版死去的真菌仍带孢子、力量和虚弱，模拟器这三个显示值已清空。同一处差异同时出现在第 99 步之后和第 100 步之前。该局留在开发集。[原版操作与记录](development_pairs/original_predator_power/ORIGINAL_RANDOM11.tar.gz) · [逐项复核](development_pairs/original_predator_power/RESULT.json)

随后在原版从头重放前 100 步，第 99 步停手，连续观察 302 帧。死亡动画结束时，真菌的孢子、力量和虚弱自行消失。我方的 2 层易伤已生效，可选动作、手牌和五条随机流均保持一致。第 100 步确认后再等 320 帧，相关字段仍然一致。这一处差异已定位到动画时间。[逐帧原版复核](development_pairs/registered_fungi_wait/REPORT.md)

| 在下一候选版合并的修复 | 原版证据 | 单项复跑 |
| --- | --- | --- |
| 史莱姆老大首次分裂 | 11 个局面、24 个决策点，另有同一回合改动 3 点血的阈值对照 | 11 局都通过旧停点，7 局随后全程通过，4 局遇到更晚的问题。[原版与逐局记录](development_pairs/registered_slime_split_family/REPORT.md) |
| 领奖或选牌期间喝果汁、熵之药水 | 7 个种子、16 条原版操作分支，核对 39 个界面及药水随机数 | 34 个相关问题局中，27 局越过旧差异，其中 20 局随后全程通过。[原版与逐局记录](development_pairs/registered_reward_bottles/REPORT.md) |
| 首领战选弃牌时操作烟雾弹 | 原版验证守护者和六火亡魂禁喝、可丢，普通敌人的对照可逃跑 | 5 个对应的原问题局均全程通过。[原始回放汇总](development_pairs/registered_hand_bottle_rules/SMOKE_RESULT.json) |

**三组合到 `a9d53c4f` 后，367 个旧问题局中有 96 局全程通过，上版为 62 局。** 新通过的 34 局里，8 局原先走不下去，26 局原先能到结局但中途有缺项。其余 271 局中，136 局自然结束但仍有缺项，135 局中断。每局从相同的开局、打法与随机数重跑两遍。96 局都保留了抵达旧出错位置之前的原始操作。[逐局独立复核](development_pairs/registered_family_candidate/AUDIT_367.json)

同版固定 704 局全部自然阵亡，沿途动作检查通过。11 局达到首轮步数上限，合计续走 269 步后到达结局。公共训练接口也走完已知心脏路线的全部 837 步。冻结验收的新一万局尚未开始。[704 局复核](development_pairs/registered_family_candidate/FIXED_704.json) · [心脏路线](development_pairs/registered_family_candidate/GYM_REPLAY.json)

另有两组单项进展。变化之轮转出的药水腰带、墨水瓶和毒素之蛋，原版逐一实际领取，也逐一实际放弃，三个原问题局随后全程通过。手牌选择期间的药水又在 22 个种子做了 30 条原版分支，记录 164 个操作边界。手牌药水单独版本在 34 个关联问题局中有 25 局全程通过。这些局数独立列出，下一次同版回归再更新总数。[变化之轮](development_pairs/registered_wheel_prize_items/REPORT.md) · [选牌期间喝药](development_pairs/registered_hand_bottle_rules/deferred/RESULT.json)

## 12 月 2 日同版复测

本地统一候选版 `83dec2cd` 合并了领奖、篝火和三形体修复。公共训练接口重新走完种子 `991784430` 的 837 次决策，第 56 层击败心脏，剩 31/66 血、74 金。第 2069 号问题局也重现了原有的 627 个动作，通过第 39 层三形体，第 40 层蛇女战仍中断。[心脏回放](development_pairs/registered_unified_candidate/GYM_REPLAY.json) · [第 2069 局](development_pairs/registered_unified_candidate/FLOOR_40.json)

在原版还原第 40 层出错前的战斗局面并真正结束回合后，敌方对象由 7 个增至 9 个，仍可出牌。模拟器底层也有 9 个对象，旧接口只容纳 7 个，丢失全部合法动作。另有一把已死亡的匕首在模拟器底层残留 2 层中毒。模拟器从开局重放，原版对照从受控战斗现场开始，两种证据分别记录。[原版与模拟器逐项核对](development_pairs/registered_dagger_boundary/PAIRED_2069.json)

本地 367 个开发问题局均已在同一版重复执行并核对逐局结果。60 局自然结束且全程通过当前检查，均重现了旧问题发生前的操作前缀。162 局自然结束但中途出现缺项，145 局仍中断，其中一局同时有规则差异。同版固定 704 局也已复测：693 局在初始步数内阵亡，11 局沿原路线续跑 269 步后全部阵亡，记录的菜单缺项为零。[704 局独立复核](development_pairs/registered_unified_candidate/FIXED_704.json)。云端已核对 100 个历史分片和输入清单，实际 Linux 游戏回放另计。[367 局独立复核](development_pairs/registered_unified_candidate/AUDIT_367.json) · [原始重放](development_pairs/registered_unified_candidate/cohort) · [云端运行说明](../../../scripts/r7_cloud/README.md)

307 个仍有问题的开发局已全部单独回到第一次出错的那一步。每局都留了种子、原动作、前后血量、楼层、敌人、道具和可选操作，并与原运行的前后两个界面核对。最常见的是敌人死亡或离场后动作不全（59 局），其次是战后奖励（47 局）。[307 局索引](development_pairs/registered_unified_candidate/FIRST_BOUNDARIES.json) · [逐局现场](development_pairs/registered_unified_candidate/FIRST_BOUNDARIES.jsonl.gz)

| 已用原版核对的修复 | 原停点 | 单项修复后的实际结果 |
| --- | --- | --- |
| 第 2069 局，蛇女 | 第 40 层的第 627 个动作后，原版仍有三个活目标，模型没有动作 | 原版在还原现场实测 17 条分支，分别攻击三个目标都命中。修复版原策略走 709 步至第 46 层自然阵亡，训练接口与模拟器 710 个状态和动作菜单对齐。[原版与逐步复核](development_pairs/registered_dagger_roster/REPORT.md) |
| 第 2076 局，三哨卫 | 第 13 层击杀右侧哨卫后，模型没有动作 | 连续两次击杀都核对了下一个可选目标、能量、抽牌与中毒。原策略第 298 步在第 16 层自然阵亡，全程检查通过。[原版与完整回放](development_pairs/registered_sentry_boundary/REPORT.md) |
| 第 1504 局，六火亡魂 | 第 16 层胜利，模型不能领奖 | 原版核实 78 金、锻造之祝福及三张候选牌，七条操作分支对齐。模拟器原策略推进至第 19 层，第 328 步在复制神龛选牌时中断。[原版、随机数对照与回放](development_pairs/registered_hexaghost_reward/REPORT.md) |

## 真机、模拟器和训练接口

静默猎手 A20 种子 `991784430` 在原版从涅奥打到击败心脏。训练接口从头重放同一串 837 次决策，同样在第 56 层获胜，剩余 31/66 血、74 金。每一步都与模拟器直接运行的 3,657 个状态值和 224 个动作的合法性标记核对。训练接口正确报告心脏胜利，终局奖励为 1.0。该种子是定向开发用例。[原版记录](development_pairs/natural_act_four/native_direct/REPORT.md) · [训练接口结果](development_pairs/registered_heart_gym/GYM_REPLAY.json)

这次全程测试补齐了第 20 层领奖时喝熵之药水的动作，以及第 25 层篝火升级时丢弃能力药水的动作。原版分别实际演练了喝药后选牌、先丢药再返回、预选后换一张同名牌等操作，双方逐项核对了结果。[第 20 层的 20 次旁支操作](development_pairs/registered_gym_reward_coverage/PAIRED.json) · [第 25 层预选后丢药](development_pairs/registered_heart_grid_belt/PAIR_discard_in_preview.json)

## 批量测试结果

| 测试 | 版本 | 结果 |
| --- | --- | --- |
| 10,000 局开发排查 | `fcf933f1` | **9,633 局通过当时的检查，212 局中断，155 局打到阵亡但中途有问题。** 8 种打法，1,583,503 次决策，最深第 42 层。[问题分类](development_pairs/development_census/CENSUS_10000.json) · [逐局数据](runs/development-joint-rewards-10000/) |
| 固定 704 局回归 | `8a1e35f7` | **704 局全部打到阵亡。** 693 局在初始步数内结束，剩余 11 局沿原路线续跑后结束。[独立复核](development_pairs/registered_retail_convergence/FIXED_704.json) · [704 局结果](regression/8a1e35f74673a90f29ca85a16b05cbc82cc519eb05c5e9c3d5a0a8de24039b5f/RESULT.json) · [11 局续跑](regression/8a1e35f74673a90f29ca85a16b05cbc82cc519eb05c5e9c3d5a0a8de24039b5f/CONTINUED_CAPS.json) |
| 前 8,600 局中 306 个问题局复跑 | `569eba87` | 45 局全程通过。123 局仍中断，136 局仍有菜单缺项，2 局仍有药水状态缺项。后续两个药水反例已在更新版上单独修复并复跑。[306 局逐项结果](development_pairs/registered_discovery_repairs/EXCEPTIONS_8600_306.json) |
| 心脏路线的训练接口复跑 | `1b7c3595` | **837/837 次决策通过**，与原版同一终局。[训练接口结果](development_pairs/registered_heart_gym/GYM_REPLAY.json) |

## 云端基础模拟：两晚随机压测

用基础 C++ 模拟器跑静默猎手 A20。每一步从模拟器自己报出的合法动作中随机选择，累计只计写入检查点的完整批次。该版本不是本页 R7 正式验收用的训练环境。

| 夜次（上海时间） | 首次启动 → 最后确认写盘 | 局数 | 步数 | 最深楼层 |
| --- | --- | ---: | ---: | ---: |
| 第 1 晚 | 11/30 23:44:35 → 12/01 06:37:37 | 6,193,000 | 301,040,261 | 18 |
| 第 2 晚 | 12/01 23:41:09 → 12/02 06:38:40 | 1,529,500 | 74,316,812 | 16 |
| 合计 | | **7,722,500** | **375,357,073** | **18** |

已计局全部阵亡，胜利、非法动作、步数超限及已记录的模拟器进程报错均为 0。两晚各有 7 次检查点恢复或续跑记录，最后一次写盘距当日 07:30 截止分别约 52 分钟和 51 分钟；不能认定跑满，未提交批次不计。观察到的是会话中断和进度停止写盘，根因未确认。12 月 2 日共享额度恢复后，按原安排停止后续夜跑。

### 与 R7 真机和训练接口交叉核对

- **结论一致，证据不混算。** 云端两晚只证明基础模拟器能执行大量随机合法动作，不检查它漏报了哪些动作，也未对比原版。云端最深第 18 层，和 R7 开发批次最深第 42 层、定向路线在第 56 层击败心脏，使用的版本或策略不同，不是互相矛盾。两晚局数不并入上面的 704 局、开发万局或冻结验收。
- 同一条路线的原版、本地和 Linux 结果现已齐全。已知种子 991784430 的 837 个动作、心脏胜利时的血量和金币均一致。新种子独立胜率另行评估。[Linux 实际运行](https://github.com/sgsss998/laoming-task-os/issues/23#issuecomment-7355848068)
- 完成双跑复核的最近一个完整 367 局批次有 189 局全程通过，178 局仍有问题。下一统一版的逐局结果正在收集。[最近完成的整批复核](development_pairs/registered_reward_and_selection/AUDIT_367.json)

<details>
<summary>云端最终检查点（源文件 SHA-256）</summary>

- 第 1 晚：`4243bf22dbac4892f6dc4bcbd5b8005871799af942c0cc345eca3e1c78872e25`
- 第 2 晚：`c6dca4fd8dc3c4dd764e90a56730e1b79df786e16ad88ce71ea32cb214c1c98f`

</details>

## S 和 A 修到了哪里

- **状态 S。** 正在选弃牌时，喝技能药水或迅捷药水会先清空药槽，等确认弃牌后才生效。旧 S 在两个用例里把喝掉和丢掉编码成相同状态。修复后能区分等待中的药效。两局均在原版从开局复现至阵亡，药效出现的时机和产生的牌已逐步对照。[两个反例和原版记录](development_pairs/registered_held_potions/REPORT.md)
- **动作 A。** 已核对 Setup 选手牌、液态记忆选弃牌，以及虱子死亡后仍可选择的目标。三形体的复验也覆盖了死亡顺序、下回合动作和最后一击奖励。第 39 层的旧停点通过后，原测试路线继续到第 40 层蛇女战，出现新的匕首记录问题。[选牌](development_pairs/registered_setup_optional/REPORT.md) · [虱子](development_pairs/registered_louse_choke/REPORT.md) · [三形体对照](development_pairs/registered_three_shapes/PAIRED.json) · [第 40 层停点](development_pairs/registered_three_shapes/NATURAL.json)

## 正式验收还差什么

基线的 307 个问题局均已留存第一次差异。单项修复只计入各自的原版见证和回放，合并的版本另做完整的 367 局复测。重点覆盖战斗结束、奖励、牌组选择和后期召唤。[已合并修复的 15 条重点路线](development_pairs/registered_choice_and_queue/CAUSAL.json) · [首领奖励现场](development_pairs/registered_boss_reward_followup/CASE_1504.json)

放大训练的标准是冻结版本后，用全新一万局验证全部自然结束，同时检查漏动作和规则差异。旧反例应全部通过，原版抽查应无实质差异，测试还须覆盖准备训练的游戏阶段。当前仍处于开发校准，大规模训练尚未启动。
