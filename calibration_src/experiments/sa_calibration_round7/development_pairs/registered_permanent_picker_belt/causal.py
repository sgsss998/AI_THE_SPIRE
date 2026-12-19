"""Replay the actual preceding card(s) and observe original Soul identities before selecting from discard."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import json,sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_hand_bottle_rules import other
from ..registered_setup_optional import original as fixture
from . import source,original

def run(spec):
    i,pick,wait,*branch=spec;case=source.files.read(source.HERE/f'CASE_{i}.json');path=source.HERE/f'CAUSAL_{i}_{pick}_{wait}{"_"+branch[0] if branch else ""}.json'
    if path.exists():return
    job=case['job'];route=case['prefix'];e,s,f=source.old.hand.replay(source.parent,job,[]);ops=[];turn_key=None;start=0
    for k,a in enumerate(route):
        v=f.state.vector;sel=e._raw.choice_metadata.get('selection') or {};task=sel.get('task_name');legal=source.old.hand.legal(f);cmd=None
        if v[7]:
            pos=(v[3],e._source._env.steps) if not ops or ops[-1]=='end' else turn_key or (v[3],e._source._env.steps);
            if turn_key!=pos:start=k;turn_key=pos
            if a<60:cmd=fixture.exits.command(a)
            elif 70<=a<75:cmd=('potion' if task else 'fightpot')+' use '+str(a-70)
            elif 75<=a<100:cmd='potion use '+str((a-75)%5)+' '+str((a-75)//5)
            elif a==172:cmd='confirm'
            elif a==179:cmd='undo'
            elif a==170:cmd='end'
            elif a==177:cmd='skip'
            elif 110<=a<170:
                cmd=('offer ' if task=='DISCOVERY' else 'replace ' if 172 in legal and 179 in legal else 'choose ')+str(a-110)
        else:turn_key=None
        ops.append(cmd);f=source.old.hand.step(s,f,a)
    assert turn_key and all(ops[start:]),(i,start,ops[start:]);e,s,f=source.old.hand.replay(source.parent,job,route[:start]);b=source.old.snapshot(e,f)
    slot=next(j for j,x in enumerate(case['inventory']) if x);name=case['inventory'][slot];bottles=[source.old.POTIONS.get(k) for k in b['belt'][:2]]
    cfg=other.smoke.inputs(dict(index=i,job=job,before=b,action=0,menu=dict(belt=bottles,floor=int(b['stats'][3]))),'dropped')
    cfg['actors']=b['rows']['rows'];cfg['room']={4:'ELITE',5:'MONSTER',7:'BOSS'}[int(b['source_phase'][2])];pos=other.physical(e)
    cfg['potion_rng']=list(other.potion_reader().stream(e._source._env));cfg.update(card_rng=pos['card'],shuffle_rng=pos['shuffle'])
    bottle=['potion '+branch[0]+' '+str(slot)] if branch else []
    follow=[]
    if branch==['use'] and name in ('ColorlessPotion','AttackPotion','PowerPotion','SkillPotion'):follow=['offer 0']
    if branch==['use'] and name=='GamblersBrew':follow=['choose 0','confirm']
    cfg['commands']=ops[start:]+bottle+(['delay next' if wait=='next' else 'delay 180'] if wait else [])+['grid '+str(pick)]+follow+['stop_after']
    def prep(root,display):(root/'plan').write_text(json.dumps(dict(cfg,display=display)));return ['-Dr7.curl='+str(root),'-Dspire.r7.picker='+str(root)]
    peer=other.peer().replace('previous=None\n    buf','waiting=False\n    previous=None\n    buf').replace('while time.monotonic()<deadline:',"""while time.monotonic()<deadline:
        if waiting:
            ack=root/'delay_elapsed'
            if not ack.exists():time.sleep(.02);continue
            ack.unlink();waiting=False;previous=None""")
    peer=peer.replace("elif mode=='unused':","""elif mode=='delay':
                if ui!='GRID':continue
            elif mode=='end':
                if ui!='NONE' or 'end' not in rights:continue
            elif mode=='fightpot':
                if ui!='NONE' or 'potion' not in rights:continue
            elif mode=='potion' and ui=='GRID':
                if 'potion' not in rights:continue
            elif mode=='grid':
                if ui!='GRID' or 'choose' not in rights:continue
            elif mode=='offer':
                if ui!='CARD_REWARD' or 'choose' not in rights:continue
            elif mode=='unused':""")
    peer=peer.replace('rows.append(dict(last,command=cmd))',"rows.append(dict(last,command=cmd,souls=json.loads((root/'soul_state').read_bytes())))");peer=peer.replace("if mode in ('undo','replace'):","""if mode=='delay':
                (root/'delay_request').write_text(cmd.split()[1]);waiting=True
            elif mode in ('undo','replace'):""").replace('print(cmd,flush=True)',"print(cmd.replace('fightpot ','potion ').replace('grid ','choose ').replace('offer ','choose '),flush=True)")
    with TemporaryDirectory() as t:
        d=Path(t);p=d/'peer.py';rf=d/'CurlRoom.java';wf=d/'FixtureHand.java';p.write_text(peer);rf.write_text(original.room());wf.write_text(other.smoke.witness());h=source.old.hand.HERE
        try:r=fixture.live.run(job['seed'],f'liquid-belt-causal-{i}-{pick}-{wait}',[rf,wf,fixture.exits.source.HERE/'PriorCasualty.java',fixture.hand.HERE.parent/'act_four_edits/rebirth/PickerClick.java',h/'bark/SoulWatch.java',h/'bark/BarkTrace.java'],p,prep)
        except Exception as exc:source.files.write(source.HERE/f'CAUSAL_FAILURE_{i}_{pick}_{wait}.json',dict(cfg=cfg,error=str(exc),start=start));return
        r.update(case=source.files.sha(source.HERE/f'CASE_{i}.json'),spec=spec,cfg=cfg,start=start,peer=source.files.sha(p));r.pop('last',None);source.files.write(path,r);print(spec,r['status'],flush=True)
if __name__=='__main__':
    bottle_run=sys.argv[1:2]==['withbottle'];intermediate=sys.argv[1:2]==['intermediate'];jobs=[];ids=set(map(int,sys.argv[2:] if bottle_run or intermediate else sys.argv[1:]));
    for p in source.HERE.glob('CASE_*.json'):
        c=source.files.read(p)
        if c['actual_page']!='LIQUID_MEMORIES_DISCARD' or ids and c['index'] not in ids:continue
        pick=len(c['snapshot']['piles'][1])-1
        if intermediate:
            assert c['index']==7710;jobs.extend((c['index'],k,'next') for k in (0,1))
        elif bottle_run:
            name=next(n for n in c['inventory'] if n);jobs.extend((c['index'],pick,0,op) for op in (('discard',) if name=='FairyPotion' else ('use','discard')))
        else:jobs.extend([(c['index'],pick,0),(c['index'],pick,1)])
    with ProcessPoolExecutor(max_workers=1) as pool:list(pool.map(run,jobs))
