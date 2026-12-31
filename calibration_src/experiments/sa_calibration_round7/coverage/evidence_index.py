"""Attach individual original-game, simulator and comparison receipts to the R6 question register."""
from collections import Counter
from experiments.sa_calibration_round6.reference import read, sha, write
from .progress import HERE, R7

EVIDENCE = (
    ("match","S/A","真机牌面与模拟器选择","12 个棋盘位置保留牌面与升级标志，交换两个不同位置会改变 S。","match_board/RESULT.json"),
    ("multi","S/A","原版目标顺序与模拟器重放","地精首领和同名随从分别受击，各自掉 9 血。","deep_state/gremlin_leader/RESULT.json"),
    ("multi","S/A","模拟器连续实走与原版召唤位置","地精补员时保留死敌的位置，验证新阵形的三个目标。","deep_state/gremlin_summons/RESULT.json"),
    ("cost","S","原版选牌规则与模拟器实体","抽牌堆的每个可选位置指向具体牌的费用和免费状态。","combat_edges/campaign_stops/skills/DRAW_LINKS.json"),
    ("handreplace","S/A","模拟器实体与原版选牌窗口","预备可以选两个同名猎杀者中的任一张，撤销重选后只有指定牌以零费放到牌顶。","deep_state/curled_setup/RESULT.json"),
    ("grid_other","S/A","原版运行、随机数与模拟器分支","首领掉落星盘后，五种顺序共核对十五次具体换牌、升级及最终随机数状态。","boss_victory/RESULT.json"),
    ("shopcard","S/A","原版运行与模拟器分支","商店星盘仪的五组卡牌已逐张验过，返回后可购买同一商店的下一件商品。","shop_orrery/TRANSACTIONS.json"),
    ("pdiscard","A","模拟器按旧轨迹逐个点选","129 个原先缺操作的普通领奖界面，补点 146 次，逐次检查瓶槽和离开后的资源。","reward_family/BELT_RECEIPTS.json"),
    ("loot","S/A","原版规则与模拟器分支","返还被杀小偷实际持有的金币，与普通金币分别领取，五条旧路线覆盖二十五种领取顺序。","reward_family/PURSE_RECEIPTS.json"),
    ("loot_relics","A","原版领取规则与模拟器分支","48 个旧战后或宝箱停点里有 34 个能继续，另有 129 条具体领取路线。","reward_family/PICKUP_RECEIPTS.json"),
    ("restextra","S/A","原版篝火规则与模拟器分支","捕梦网触发回血和三选一，验过三张牌、跳过，以及丢药后执行上述四项。","reward_family/REST_RECEIPTS.json"),
    ("bossreward","S/A","原版首领宝箱与模拟器分支","打开、关闭、选遗物及不拿遗物进入第二幕分别有实走记录。","boss_victory/RESULT.json"),
    ("heart","S/A","原版战斗逻辑定向对照","盾矛和心脏的 35 个定向战斗片段，逐步检查 2769 组字段。","deep_state/fights/RESULT.json"),
    ("fungus_opts","A","模拟器连续实走与原版规则","场上同时有死菌兽和寄生怪时，三张攻击药水候选和跳过均能独立执行。","deep_state/fungal_parasite/OFFERS.json"),
    ("map23","S/A","模拟器从开局推进","另一颗发展种子从开局打到第二幕 21 层，重新从头运行得到相同轨迹。","deep_state/natural/development8/5049924155733480102-v23.json"),
)


def run():
    previous = read(HERE/"REGISTER.json")
    rows = {r["id"]:dict(r,additional=[]) for r in previous["previous"]}
    for key, side, source, claim, file in EVIDENCE:
        rows[key]["additional"].append(dict(side=side,source=source,scope=claim,path=file,sha256=sha(R7/file)))
    assert len(rows)==43
    write(HERE/"EVIDENCE_V25.json",dict(edition="v25",reference=sha(HERE/"REGISTER.json"),
          questions=list(rows.values()), new_questions=previous["new_questions"],
          receipts=len(EVIDENCE), covered_in_this_update=len(set(x[0] for x in EVIDENCE)),
          source_types=dict(Counter(x[2] for x in EVIDENCE)), game_wide_percentage=None))


if __name__ == "__main__":
    run()
