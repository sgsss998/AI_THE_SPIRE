from ..registered_looter_terminal.audit import RETAIL,read_packed
from . import candidate,source
def run():
    i=5691;h=source.HERE;db=source.roster.d;sig=candidate.interface_signature().state_sha256
    outcomes=[]
    for name in ('5691-retail_110_172','5691-retail_172'):
        p=h/f'ORIGINAL_{name}.json';o=db.read(p);q=h/'paired'/sig/f'{name}.json';d=db.read(q)
        assert o['status']=='settled' and o['source']==RETAIL and o['case']==db.sha(h/'CASE_5691.json')
        assert d['source']==db.sha(p) and len(d['rows'])==len(o['rows']) and all(not row['differences'] for row in d['rows'])
        ix=-3 if name.endswith('110_172') else -2
        retain=o['rows'][ix];after=o['rows'][-1]
        assert retain['screen']=='HAND_SELECT' and retain['menu']['can_pick_zero'] and len(retain['actors'])==len(after['actors'])==5
        assert after['turn']==retain['turn']+1 and not d['rows'][ix]['gaps'] and not d['rows'][-1]['gaps']
        outcomes.append(dict(variant=name,original=db.sha(p),paired=db.sha(q),decisions=len(d['rows']),objects=d['instances'],menu=d['rows'][ix]['menu']))
    r=h/'routes'/sig/f'{i}.json';result=db.read(r);old=source.record(i)[1]
    assert result['same_prefix']==result['old']==338 and result['actions']>338 and result['route']==db.sha(r.with_suffix('.json.gz'))
    assert read_packed(r.with_suffix('.json.gz'))['actions'][:338]==old['inputs']
    refs=h/'CONTROLS.json';assert db.read(refs)['signature']==sig and len(db.read(refs)['cases'])==3
    total=sum(x['decisions'] for x in outcomes)
    db.write(h/'AUDIT.json',dict(signature=sig,source_signature=old['signature'],retail=RETAIL,branches=outcomes,
        original_decisions=total,controls=db.sha(refs),route=result))
    (h/'REPORT.md').write_text(f'# 史莱姆分裂后的留牌\n\n开发局 5691 在第338步打算结束回合。实际游戏先要求选择是否保留唯一一张手牌，这时五个怪物位置仍在。两条原版分支从活着的老大一路实打到这个决定，分别留牌、空选确认。共对照 {total} 个决策，原版菜单、五个怪物与退场者、卡牌实例、费用和随机流逐帧一致。\n\n同一策略越过第338步，在第{result["actions"]}步遇到下一项死亡边界。另三个不适用的死亡或弃牌场景仍保留各自原来的决定。\n\n组合入口 candidate.wrap，冻结签名 {sig}。\n')
    db.write(h/'FILES.json',{str(p.relative_to(h)):db.sha(p) for p in sorted(h.rglob('*')) if p.is_file() and p.name!='FILES.json' and '__pycache__' not in p.parts})
    print(sig,total,result['actions'],flush=True)
if __name__=='__main__':run()
