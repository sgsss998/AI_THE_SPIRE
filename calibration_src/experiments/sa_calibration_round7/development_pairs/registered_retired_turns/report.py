from pathlib import Path
import json,hashlib
h=Path(__file__).resolve().parent
a=json.loads((h/'AUDIT.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
lines=['# 已死亡敌人跨到下一回合','','在冻结版 a39 的 35 个死亡停点中，7 局在敌人早已死亡、玩家按结束回合、下一回合已经开始时失去了全部可用动作。涉及真菌、虱子、史莱姆、邪教徒和地精。','','原版逐局从怪物仍活着的现场打出致死动作，再按原路线重做后续操作。7 个目标决策的敌人、状态、血量、能量、手牌实体、费用、完整菜单以及敌人、洗牌、卡牌三条随机流全对上。7 条原版分支累计采到 '+str(a['sum_original_frames'])+' 个决策。前面另有 '+str(a['other_frames_with_findings'])+' 帧中，原版已清去死敌图标，模型仍显示。原始记录按帧保留。','','运行时要求怪物顺序和实际槽位稳定，没有新死者、半死或逃跑标记。同一输入还在独立模拟副本中再执行一次。仅从尸体移走状态后，活体双方、随机流、卡牌和资源均相同才放行。每局都试过清除活体或跨错回合，全部被拒。','','| 局号 | 旧停点 | 同策略复跑 | 结果 |','|---:|---:|---:|---|']
for r in a['cases']:
 result='自然阵亡' if r['terminal']=='loss' else '碰到下一处未验死亡边界'
 lines.append(f"| {r['index']} | {r['first_stop']} | 第 {r['actions']} 步，第 {r['floor']} 层 | {result} |")
lines.extend(['','第 1826 局按结束回合后仍在本回合的留牌界面。原版实打留一张再确认，回合这时才递增。该对照在本版仍停在第 198 步。','','fixture 的历史尝试均保留。第 6362 和 5809 局的首次尝试缺少原版每回合能量，第 8853 局未恢复虱子的前两次意图。修正初始物理属性后重做，最终逐帧绑定采用 energy、exact、later 中对应的独立原版记录。','','可组合入口为 candidate.wrap。运行在 a39 上的签名为 '+a['signature']+'。各局的原始指纹、真实回合、后续停点和较早的每条差异见 AUDIT.json。',''])
(h/'REPORT.md').write_text('\n'.join(lines))
(h/'FILES.json').write_text(json.dumps({str(p.relative_to(h)):sha(p) for p in sorted(h.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.name!='FILES.json'},indent=2)+'\n')
