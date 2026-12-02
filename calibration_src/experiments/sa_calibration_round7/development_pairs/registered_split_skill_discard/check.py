from . import source,candidate
from ..registered_looter_terminal.audit import RETAIL,read_packed

def run():
    h=source.HERE;db=source.roster.d;sig=candidate.interface_signature().state_sha256;branches=[];routes=[]
    roots={3962:5,4704:7,6545:3}
    for idx in (3962,4704,-4704,6545):
        i=abs(idx);drops=idx<0
        native=h/(f'ORIGINAL_{i}_discard_110_172.json' if drops else f'ORIGINAL_{i}_110_172.json')
        match=h/'paired'/sig/(f'{i}_105_110_172.json' if drops else f'{i}_110_172.json')
        game=db.read(native);p=db.read(match)
        assert game['source']==RETAIL and game['status']=='settled' and game['case']==db.sha(h/f'CASE_{i}.json')
        assert p['signature']==sig and p['source']==db.sha(native) and len(p['rows'])==len(game['rows'])
        assert all(not r['differences'] for r in p['rows']) and all(not r['gaps'] for r in p['rows'][-4:])
        assert len(game['rows'][-1]['actors'])==roots[i] and game['rows'][0]['actors'][0]['id']=='SlimeBoss'
        if drops:
            pre,post=game['rows'][-4:-2]
            assert pre['command']=='potion discard 0' and pre['screen']==post['screen']=='HAND_SELECT'
            assert pre['belt']==['FairyPotion','Potion Slot'] and post['belt']==['Potion Slot','Potion Slot']
            for key in ('hp','block','energy','turn','held','draw','hand','discard','exhaust','actors'):assert pre[key]==post[key]
        branches.append(dict(index=i,slots=roots[i],dropped_fairy=drops,original=db.sha(native),paired=db.sha(match),decisions=len(p['rows']),
            card_instances=p['instances'],all_frames_without_gaps=all(not x['gaps'] for x in p['rows'])))
        if drops:continue
        src,c=source.record(i);file=h/'routes'/sig/f'{i:04}.json';r=db.read(file);raw=file.with_suffix('.json.gz');trace=read_packed(raw)
        assert r['old']==r['same_prefix']==len(c['inputs']) and trace['actions'][:r['old']]==c['inputs'] and r['actions']>r['old']
        assert r['reason']=='loss' and r['semantic'] is None and r['first_partial'] is None and r['route']==db.sha(raw) and trace['determinism']['matched']
        routes.append(dict(index=i,old=r['old'],actions=r['actions'],floor=r['floor'],reason=r['reason'],first_partial=r['first_partial'],route=db.sha(raw),source=db.sha(src)))
    controls=db.read(h/'CONTROLS.json');bad=db.read(h/'BAD_RECEIPTS.json')
    assert controls['signature']==sig and len(controls['cases'])==4 and bad['version']==sig and all(bad['rejected'].values())
    frames=sum(b['decisions'] for b in branches)
    db.write(h/'AUDIT.json',dict(signature=sig,parent=candidate.base.interface_signature().state_sha256,retail=RETAIL,paired=branches,
        original_decisions=frames,registered=routes,archived_controls=db.sha(h/'CONTROLS.json'),altered_receipts=db.sha(h/'BAD_RECEIPTS.json')))
    lines=['# 分裂后的生存者和杂技弃牌','','原版从仍活着的史莱姆老大开始，重做分裂、弃牌和确认。在有三个、五个、七个敌人位置的三局中，旧版都丢失了选牌这一整组动作。第 4704 局还走了一次在选牌中先丢瓶中精灵的分支。四次原版运行累计 '+str(frames)+' 个决策，逐帧比对了全部位置、意图、伤害、状态、卡牌实例与费用、完整菜单、药栏及三条随机流。','','七个位置的一局额外发现了状态错误。已经分裂的父体会被重新写回分裂前的攻击意图。死亡的两只中史莱姆会丢失原版最后显示的意图，在下一回合也会错误保留中毒。修复把从活体观察到的决策历史同死者的身份、出生位置、回合绑定，保留同一回合仍显示的中毒，待真正进入下一回合后清除。每次修正附带可复核的实体和字段，原来所有动作与其他状态照常核对。','','| 开发局 | 敌人位置 | 旧停点 | 同策略复跑 |','|---:|---:|---:|---|']
    for r in routes:lines.append(f'| {r["index"]} | {roots[r["index"]]} | {r["old"]} | 第 {r["actions"]} 步，第 {r["floor"]} 层自然阵亡 |')
    lines.extend(['','三局均完整复跑，途中零登记异常。针对四个不同机制的开发局保留原有结果。另对正确的现场分别伪造了活体目标、玩家血量和动作掩码，三项均被审核器拒绝。','','组合入口 candidate.wrap，冻结签名 '+sig+'。'])
    (h/'REPORT.md').write_text('\n'.join(lines)+'\n')
    db.write(h/'FILES.json',{str(p.relative_to(h)):db.sha(p) for p in sorted(h.rglob('*')) if p.is_file() and p.name!='FILES.json' and '__pycache__' not in p.parts})
    print(sig,frames,[(r['index'],r['actions']) for r in routes],flush=True)
if __name__=='__main__':run()
