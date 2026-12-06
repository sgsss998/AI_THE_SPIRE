"""Restore the authentic fight, open Liquid Memories and use each remaining potion on that original grid."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import json,sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_selection_controls import original as engine
from ..registered_hand_bottle_rules import other
from ..registered_setup_optional import original as fixture
from . import source

def room():
    return engine.room().replace('case "THIEVERY":','case "LOSE_DEXTERITY":return new LoseDexterityPower(owner,amount);case "THIEVERY":').replace('case "RED_LOUSE":','case "ACID_SLIME_L":return new AcidSlime_L(offset,0);case "SPIKE_SLIME_L":return new SpikeSlime_L(offset,0);case "RED_LOUSE":')
def data(c,slot):
    s=c['snapshot_before'];action=c['prefix'][-1];assert 70<=action<75 and c['actual_page']=='LIQUID_MEMORIES_DISCARD'
    case=dict(c,action=action,before=s,menu=dict(belt=c['inventory'][:2],floor=int(s['stats'][3])))
    cfg=bind(other.inputs,parent=source.parent)(case,slot,'use');return cfg

def run(spec):
    i,op,point=spec;c=source.files.read(source.HERE/f'CASE_{i}.json');slot=next(j for j,x in enumerate(c['inventory']) if x);name=c['inventory'][slot]
    path=source.HERE/f'RETAIL_{i}_{op}_{point}.json'
    if path.is_file():return
    if 70<=c['prefix'][-1]<75:
        cfg=data(c,slot);cmds=[cfg['commands'][0]];assert cmds==[f'potion use {c["prefix"][-1]-70}']
    else:
        causal,=source.HERE.glob(f'CAUSAL_{i}_*_0.json');proof=source.files.read(causal);cfg=proof['cfg'];cmds=cfg['commands'][:-2]
        assert cmds[-1]=='confirm' and proof['case']==source.files.sha(source.HERE/f'CASE_{i}.json')
    target=' '+str(point) if point>=0 else ''
    if op!='retain':cmds.append(('reject ' if op=='reject' else '')+f'potion {"discard" if op=="discard" else "use"} {slot}'+target)
    cmds.append('grid 0')
    if op=='use' and name in ('ColorlessPotion','PowerPotion','SkillPotion','AttackPotion'):cmds+=['offer 0']
    if op=='use' and name=='GamblersBrew':cmds+=['choose 0','confirm']
    cmds+=['stop_after'];cfg['commands']=cmds
    def prep(root,display):(root/'plan').write_text(json.dumps(dict(cfg,display=display)));return ['-Dr7.curl='+str(root),'-Dspire.r7.picker='+str(root)]
    peer=other.peer().replace("elif mode=='unused':","""elif mode=='grid':
                if ui!='GRID' or 'choose' not in rights:continue
            elif mode=='offer':
                if ui!='CARD_REWARD' or 'choose' not in rights:continue
            elif mode in ('potion','reject') and ui=='GRID':
                if 'potion' not in rights:continue
            elif mode=='unused':""").replace('print(cmd,flush=True)',"print(cmd.replace('grid ','choose ').replace('offer ','choose '),flush=True)")
    with TemporaryDirectory() as tmp:
        d=Path(tmp);p=d/'peer.py';f=d/'CurlRoom.java';w=d/'FixtureHand.java';peer=peer.replace('rows.append(dict(last,command=cmd))',"rows.append(dict(last,command=cmd,souls=json.loads((root/'soul_state').read_bytes())))")
        p.write_text(peer);f.write_text(room());w.write_text(other.smoke.witness())
        try:r=fixture.live.run(c['job']['seed'],f'liquid-picker-{i}-{op}-{point}',[f,w,fixture.exits.source.HERE/'PriorCasualty.java',fixture.hand.HERE.parent/'act_four_edits/rebirth/PickerClick.java',source.old.hand.HERE/'bark/SoulWatch.java'],p,prep)
        except Exception as exc:source.files.write(source.HERE/f'FAIL_{i}_{op}_{point}.json',dict(error=str(exc),cmds=cmds));print(i,op,'fail',exc,flush=True);return
        r.update(peer=source.files.sha(p),spec=spec,cfg=cfg,case=source.files.sha(source.HERE/f'CASE_{i}.json'));r.pop('last',None);source.files.write(path,r);print(i,op,point,r['status'],flush=True)

def jobs():
    result=[]
    for p in source.HERE.glob('CASE_*.json'):
        c=source.files.read(p)
        if c['actual_page']!='LIQUID_MEMORIES_DISCARD' or not c['current_gaps']:continue
        n=next(x for x in c['inventory'] if x);ts=[j for j,r in enumerate(c['snapshot_before']['rows']['rows']) if r['targetable']] if n in ('Weak Potion','FearPotion','Fire Potion','Poison Potion') else [-1]
        result.extend((c['index'],'reject' if n=='FairyPotion' else 'use',j) for j in ts);result.append((c['index'],'discard',-1))
        if n=='Explosive Potion':result.extend((c['index'],'use',j) for j,z in enumerate(c['snapshot']['rows']['rows']) if z['targetable'])
    return result
if __name__=='__main__':
    work=jobs();ids={int(x) for x in sys.argv[1:]};work=[j for j in work if not ids or j[0] in ids]
    with ProcessPoolExecutor(max_workers=1) as pool:list(pool.map(run,work))
