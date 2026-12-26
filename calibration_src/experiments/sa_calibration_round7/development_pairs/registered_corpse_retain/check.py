from pathlib import Path
from . import candidate,original
from ..registered_retired_turns import cohort
from ..registered_looter_terminal.audit import RETAIL,read_packed

def run():
    db=original.early.parent.direct.survey.d;h=original.HERE;sig=candidate.interface_signature().state_sha256;branches=[]
    for variant,folder in [('chosen',cohort.original.HERE/'retained'),('empty',h)]:
        source=folder/'ORIGINAL_1826_present.json';native=db.read(source);p=h/'comparison'/variant/'paired'/sig/'1826.json';paired=db.read(p)
        assert native['source']==RETAIL and native['status']=='settled' and db.sha(source)==paired['original'] and paired['signature']==sig
        assert len(native['rows'])==len(paired['rows']) and all(not x['differences'] for x in paired['rows'])
        start=native['rows'][7];after=native['rows'][-1];selection=start['menu'];hand=start['witness']['hand']
        assert start['turn']==3 and after['turn']==4 and start['screen']=='HAND_SELECT' and selection['can_pick_zero'] and selection['max_cards']==1
        assert 'confirm' in start['rights'] and 'choose' in start['rights']
        selected=hand[0][0] if variant=='chosen' else None
        if selected:
            assert native['rows'][8]['menu']['selected'][0]['uuid']==selected and selected in [c[0] for c in after['witness']['hand']]
        else:assert not selection['selected'] and start['command']=='confirm'
        branches.append(dict(variant=variant,source=db.sha(source),paired=db.sha(p),frames=len(paired['rows']),physical_cards=len(paired['instances']),
            source_actions=native['additional_choices'],selected=selected,menu=paired['rows'][7]['menu']))
    controls=db.read(h/'CONTROLS.json');assert controls['signature']==sig and len(controls['cases'])==3
    route=h/'routes'/sig/'1826.json';r=db.read(route);gz=route.with_suffix('.json.gz');orig,old=cohort.record(1826)
    assert r['same_prefix']==r['old']==198 and r['actions']>198 and r['route']==db.sha(gz)
    trace=read_packed(gz);assert trace['actions'][:198]==old['inputs'] and trace['determinism']['matched'] and not r['semantic']
    db.write(h/'AUDIT.json',dict(signature=sig,source_version=candidate.base.interface_signature().state_sha256,
        original=RETAIL,old_packet=db.sha(orig),branches=branches,original_decisions=sum(b['frames'] for b in branches),
        previous_stop=r['old'],outcome=r,controls=db.sha(h/'CONTROLS.json')))
    report=['# 有尸体时的单张留牌','','第 1826 局第 198 步，玩家点击结束回合，原版先让玩家决定留哪张牌。本版保留了仍活着的史莱姆和已死的真菌，重新开放每张可留手牌以及空选确认。选择或确认前，必须核过旧尸体、卡牌实体、全部可选动作及同一步的独立物理副本。','','从真菌仍活着的同一局面出发，原版分别实际保留第一张牌，以及直接不留牌。两次确认后才开始下一回合。两条原版路径共 '+str(sum(b['frames'] for b in branches))+' 个决策，与本版的菜单、卡牌实体、随机流和双方状态逐帧一致。','','旧策略从第 198 步走到第 '+str(r['actions'])+' 步，此处遇到下一项死亡边界。另三个原有反例的物理状态和停点保持一致。','','可组合入口为 candidate.wrap。签名 '+sig+'。']
    (h/'REPORT.md').write_text('\n'.join(report)+'\n')
    db.write(h/'FILES.json',{str(p.relative_to(h)):db.sha(p) for p in sorted(h.rglob('*')) if p.is_file() and p.name!='FILES.json' and '__pycache__' not in p.parts})
    print(sig,[(x['variant'],x['frames']) for x in branches],r['actions'],flush=True)
if __name__=='__main__':run()
