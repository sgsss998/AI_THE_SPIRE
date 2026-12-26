"""Seal the separately verified ordinary-start routes, controlled originals and tactical scope."""
from pathlib import Path
import gzip
import json
from .source import HERE,campaign
def run():
    fights=[]
    for label,end,record in [('TWINS','twin-first','TWINS_TERMINAL_PAIR'),('CLOAK_TWINS','cloak-twins','CLOAK_TWINS_CHECKS'),('PATIENT_TWINS','patient-twins','PATIENT_TWINS_CHECKS')]:
        with gzip.open(HERE/(label+'_RETAIL.json.gz'),'rt') as fd:raw=json.load(fd)
        checklist=campaign.read(HERE/(record+'.json'));assert not checklist['issues']
        final=raw['rows'][-1]['snapshot']['game_state'];opening=raw['rows'][0]['snapshot']['game_state']
        assert raw['reason']=='recorded terminal' and final['screen_type']=='GAME_OVER'
        assert not any(x['diff'] for x in raw['rows'])
        fights.append(dict(native=label+'_RETAIL.json.gz',states=checklist['steps'],groups=checklist['fields'],inputs=len(raw['rows'])-1,
            opened_hp=opening['current_hp'],final_hp=final['current_hp'],floor=final['floor'],turn=final['combat_state']['turn'],
            enemies={m['id']:m['current_hp'] for m in final['combat_state']['monsters']}))
    c=campaign.read(HERE/'PUBLISH_CULTISTS.json')
    body=[
        '# 静默猎手 A20 三把钥匙的第 50、51 层实测','',
        '同一普通开局的最远实测是第 51 层。第 48 层多拿一张升级的斗篷与匕首，第 49 层升级催化剂，从涅奥开始重放 1,278 个公开操作，三把钥匙齐全，15/91 血进入第二场首领战。最好的一条路线又打了 56 步，死亡时唐努 80 血、德卡 234 血。这次还没有从这局自然进入第四幕。','',
        '普通开局的完整动作来自模拟器。在原版中重建已经到达的首领局面，随后逐步发出相同操作，独立比较手牌、药水、能量、护甲、敌人、能力和阵亡。原版整段验证从首领战开场算起。','',
        '| 进场血量 | 原版操作 | 核对画面 | 核对项 | 最后唐努 / 德卡 |','| --- | --- | --- | --- | --- |']
    for f in fights:body.append(f"| {f['opened_hp']} | {f['inputs']} | {f['states']} | {f['groups']} | {f['enemies']['Donu']} / {f['enemies']['Deca']} |")
    body.extend(['','第 50 层抓到两处直接影响模型选择的问题。','',
        '1. 觉醒者的信徒死亡时，手里有敏捷药水和瓶中精灵，原版仍有九个合法操作，旧模型全部关闭。修复后可以打任一存活敌人、喝敏捷、丢任一瓶、结束回合，以及随后弃牌或保留手牌。敏捷在选牌时饮用，要等确认后才结算。17 条原版输入分支、81 个画面、1,296 组对照通过。另外专门实测一次，无需玩家操作，死亡动画结束后尸体身上的能力会自行消失。30 处过渡显示差别保留在逐帧记录里。','',
        '2. 两只信徒已死、觉醒者还在第一形态，夜魇应当能复制手中的牌。七张自然手牌逐个选过，包括两张同名的逃脱计划。原版另用两张同名仪式匕首分别复测，两次都能准确选到指定实体，丢药保留选中状态，确认后下回合生成三张。','',
        '第 51 层还补上了神气制胜的终局倒计数。原版死亡画面有 5 次，旧版读成 0。修复后 7 血开局的 262 组核对全通过。','',
        '第 48 层四个真实奖励选项都实跑过。跳过时能以 7 血进入双子，拿升级斗篷与匕首能以 15 血进入双子。拿灾祸或升级的隐秘打击，两条实测路线均死在觉醒者第二形态，首领分别剩下 115 和 104 血。','',
        '另一路把第 45 层取得的敏捷药水保持到双子。7 血入场喝药，限定预算搜索了 100 万个去重后的首回合局面，544,020 个走到回合末，无生还记录。此数只统计这次搜索。'])
    (HERE/'REPORT.md').write_text('\n'.join(body)+'\n')
    campaign.write(HERE/'ENDGAME_RESULTS.json',dict(seed=17318761558521421398,retail_seed='54D7M0C6W4H98',ordinary_opening='cloak-full.json',
        ordinary_prefix=1278,maximum_reached_floor=51,act4_ordinary_reached=False,original_fights=fights,
        cultist_originals=c['controlled_originals'],cultist_reports='PUBLISH_CULTISTS.json',dream_reports='PUBLISH_DREAM.json',old_twins='PUBLISH_TWINS.json'))
    names=('REPORT.md ENDGAME_RESULTS.json cloak_pair.py cloak_peer.py patient_pair.py cloak_checks.py report.py '
        'CLOAK_TWINS_POSITION.json CLOAK_TWINS_RETAIL.json.gz CLOAK_TWINS_CHECKS.json PATIENT_TWINS_POSITION.json PATIENT_TWINS_RETAIL.json.gz PATIENT_TWINS_CHECKS.json '
        'PUBLISH_CULTISTS.json PUBLISH_DREAM.json PUBLISH_TWINS.json cloak-full.json cloak-twins.json patient-twins.json '
        'first-turn-7.json dex-at-twins.json dex-twins-first.json second_bottle.py turn.py turn.cpp.inc '
        'alternate_camp.py rest-opening.json rest-carry.json wraith-opening-carry.json nightmare-wraith.json bane-opening.json bane-first.json strike-opening.json strike-first.json').split()
    provenance={str((HERE/p).relative_to(HERE.parents[3])):campaign.sha(HERE/p) for p in names}
    campaign.write(HERE/'PUBLISH_ENDGAME.json',dict(scope='Read the three included module manifests for code dependencies and individual receipts.',files=provenance))
    print(fights)
if __name__=='__main__':run()
