# 神气制胜倒计数，3446 项状态、224 个动作

上一版为 returned_shop_and_jaw_thorns，状态长度 3445。新模型在末尾新增第 3446 个值，零基索引 3445。0 表示当前没有生效的「神气制胜」，1–5 是还要打几张牌才触发；单次全体伤害继续由原索引 974 表示。上一版所有状态与动作位置保持原编号，商店随机数占 3430–3438，大锅遗物的暂存药水占 3439–3444。

## 使用

默认发行入口为本包的 edition。其他已有六个大锅状态的兼容版可用 compose.wrap(parent, parent.interface_signature()) 装配。从候选模块导出 panache_parent、make_engine、make_session、interface_signature、checks；geometry.for_runtime 和 geometry.describe 可校验签名、状态长度与原有七敌位置。

Gym 入口为 gym_env.make。传入上一版模块名会创建原有 3445 维环境，传入本版模块名会创建 3446 维环境。MaskablePPO 的 freeze_policy 使用现有的签名绑定，旧权重可在原版重载，新权重可在本版重载。若权重绑定另一版，加载失败。TRAINER.json 包含两版各自的真实前向、执行一项合法动作及权重保存、重载。优化器更新为零。

## 复核

prefix 从涅奥重放带三钥的开发局并登记旧动作序列在当前父版需要补点的营火继续。verify 在这条路线中固定牌序、目标和所有其他状态，对比倒计数为 1 和 2 的两份受控局面。original_pair 在独立准备的原版第 44 层战斗逐步重放七个观测和六次真实出牌。training_test 复核模型读取。lock 将代码、证据和前后版本签名写入同一份 LOCK.json。

本目录只追加状态。第 48 层弃牌后群体伤害结算、恢复存活物理目标的动作修复，另由上级目录的 session.attach 加载。
