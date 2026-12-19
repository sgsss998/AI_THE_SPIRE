"""Audit the four game objects, both alternative gestures and the original game's queued copy template."""
from pathlib import Path
import gzip,json,sys,hashlib
from .original import HERE,BRANCHES
from experiments.ordinary_reward_hooks193.audit import RETAIL
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def run(long=False):
    prefix='FROM_BOTH_LIVE' if long else 'ORIGINAL'
    case=HERE/'CASE_9266.json' if long else HERE.parent/'registered_corpse_hand_selection/CASE_9266.json'
    facts=[]
    for name,ops in BRANCHES.items():
        p=HERE/f'{prefix}_{name}.json.gz';doc=json.load(gzip.open(p))
        assert doc['status']=='settled' and doc['seed']==1500686080558368821 and doc['case']==sha(case) and doc['source']==RETAIL
        rows=doc['rows'];k=3 if long else 0
        if long:
            assert [r['command'] for r in rows[:4]]==['play 3 0','play 5 0','end','play 4']
            assert [r['hp'] for r in rows[:4]]==[15,15,15,9]
            assert [[m['hp'] for m in r['witness']['enemies']] for r in rows[:4]]==[[11,14],[11,14],[5,14],[0,3]]
            assert rows[2]['witness']['enemies'][0]['powers']=={'Poison':6,'CorpseExplosionPower':1}
        menu=rows[k+1];hand=menu['witness']['hand'];ids=[v[0] for v in hand]
        assert [x[1] for x in hand]==['Neutralize','AscendersBane','Strike_G','Strike_G'] and len(set(ids))==4
        assert [r['command'] for r in rows[k:]]==['play 4',*ops,'confirm','stop']
        live=list(ids);selected=None
        for r,op in zip(rows[k+1:-2],ops,strict=True):
            assert [x[0] for x in r['witness']['hand']]==live
            assert [x[0] for x in r['witness']['selected']]==([selected] if selected else [])
            if op.startswith('undo'):
                assert selected;live.append(selected);selected=None
            else:
                target=live.pop(int(op.split()[1]))
                if selected:live.append(selected)
                selected=target
        pre,post=rows[-2:];chosen,=pre['witness']['selected']
        assert chosen[0]==selected and 'confirm' in pre['rights'] and [x[0] for x in post['witness']['hand']]==live+[selected]
        power,=[z for z in post['player']['powers'] if z['id']=='Night Terror']
        assert power['amount']==3 and power['card']['id']==chosen[1] and power['card']['upgrades']==chosen[2] and power['card']['uuid'] not in ids
        assert all(r['witness']['enemies'][0]['powers']=={} and [m['hp'] for m in r['witness']['enemies']]==[0,3]
                   and r['hp']==9 and r['gold']==99 for r in rows[k:])
        facts.append(dict(branch=name,source=sha(p),name=p.name,physical_slot=ids.index(selected),selected_uuid=selected,
                          card=chosen[1],template_uuid=power['card']['uuid'],copies=power['amount'],steps=len(rows)-1))
    assert [a['physical_slot'] for a in facts[:4]]==[0,1,2,3]
    out=dict(index=9266,seed=1500686080558368821,original_jar=RETAIL,archived_position=sha(case),
             observations=facts,run_source=sha(HERE/('opening.py' if long else 'original.py')),audit_source=sha(Path(__file__)),
             conditions='original restored before either louse took damage' if long else 'original restored after first louse finished dying')
    file=HERE/(prefix+'_VERIFIED.json');file.write_text(json.dumps(out,indent=2)+'\n');print(file.name,len(facts),flush=True)
if __name__=='__main__':run('--from-live' in sys.argv)
