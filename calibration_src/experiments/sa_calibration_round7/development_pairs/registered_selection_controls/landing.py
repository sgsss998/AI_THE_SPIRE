"""Observe native card movement starting before the previous plays that create the pending card."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,sys
from concurrent.futures import ProcessPoolExecutor
from . import source,original
from ..registered_hand_bottle_rules import other
from ..registered_setup_optional import original as fixture

def run(spec):
    index,pick,wait,*traced=spec
    base=source.files.read(source.HERE/f'CASE_{index}.json');job=base['job'];route=base['prefix']
    # Locate the first decision in this combat from the unchanged original action history.
    e=source.parent.make_engine(process_words=job['process_rng']['initial_words'],purchase_sound=job['process_rng']['shop_pitch'])
    s=source.parent.make_session(e);f=s.reset(job['seed']);timeline=[];start=0
    for k,a in enumerate(route):
        z=f.state.vector
        if z[7] and (not timeline or not timeline[-1]['combat']):start=k
        op=fixture.exits.command(a) if 0<=a<60 else None
        if 70<=a<75:op=f'fightpot {a-70}'
        if 110<=a<170:
            task=e._raw.choice_metadata['selection'].get('task_name')
            op=('offer ' if task=='DISCOVERY' else 'choose ')+str(a-110)
        if a==172:op='confirm'
        timeline.append(dict(combat=bool(z[7]),op=op))
        f=source.hand.step(s,f,a)
    if index==6248:
        # The Skill Potion can create Nightmare at zero cost; restore before that actual roll.
        start=max(j for j,a in enumerate(route[:-1]) if 70<=a<75)
    old=route[:start];e,_,f=source.hand.replay(source.parent,job,old)
    b=source.snapshot(e,f)
    cfg=original.inputs(base,next(j for j,w in enumerate(base['menu']['belt']) if w),'use')
    lookup=fixture.exits.paired.source.POTIONS
    c=dict(base,before=b,action=0,menu=dict(base['menu'],belt=[lookup.get(z) for z in b['belt'][:2]]))
    c0=fixture.exits.REL
    cfg.update(original.other.smoke.inputs(c,'dropped'))
    cfg['room']={4:'ELITE',5:'MONSTER'}[int(b['source_phase'][2])]
    cfg['actors']=b['rows']['rows'];cfg['potion_rng']=list(other.potion_reader().stream(e._source._env))
    pos=other.physical(e)
    for name in ('card','shuffle'):cfg[name+'_rng']=pos[name]
    active=[z['op'] for z in timeline[start:]]
    assert all(active),(index,start,active)
    slot=next(j for j,w in enumerate(base['menu']['belt']) if w)
    cfg['commands']=active+['potion use '+str(slot),'choose 0','confirm']
    if index!=6248:cfg['commands']+=['delay 180']*wait+['grid '+str(pick)]
    else:cfg['commands']+=['delay 180']*wait
    cfg['commands']+=['stop_after']
    def prep(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)));return ['-Dr7.curl='+str(root),'-Dspire.r7.picker='+str(root)]
    with TemporaryDirectory() as tmp:
        folder=Path(tmp);rf=folder/'CurlRoom.java';wf=folder/'FixtureHand.java';peer=folder/'peer.py'
        rf.write_text(original.room());wf.write_text(other.smoke.witness())
        text=other.peer()
        text=text.replace('previous=None\n    buf','waiting=False\n    previous=None\n    buf')
        text=text.replace('while time.monotonic()<deadline:',"""while time.monotonic()<deadline:
        if waiting:
            ack=root/'delay_elapsed'
            if not ack.exists():time.sleep(.02);continue
            ack.unlink();waiting=False;previous=None""")
        text=text.replace("elif mode=='unused':","""elif mode=='delay':
                if ui not in ('GRID','NONE'):continue
            elif mode=='fightpot':
                if ui!='NONE' or 'potion' not in rights:continue
            elif mode=='grid':
                if ui!='GRID' or 'choose' not in rights:continue
            elif mode=='offer':
                if ui!='CARD_REWARD' or 'choose' not in rights:continue
            elif mode=='unused':""")
        text=text.replace('rows.append(dict(last,command=cmd))',"rows.append(dict(last,command=cmd,souls=json.loads((root/'soul_state').read_bytes())))")
        text=text.replace("if mode in ('undo','replace'):","""if mode=='delay':
                (root/'delay_request').write_text(cmd.split()[1]);waiting=True
            elif mode in ('undo','replace'):""")
        text=text.replace('print(cmd,flush=True)',"print(cmd.replace('fightpot ','potion use ').replace('grid ','choose ').replace('offer ','choose '),flush=True)")
        text=text.replace('dict(status=status,rows=rows,errors=errors,last=last)',"dict(status=status,rows=rows,errors=errors,last=last,history=[json.loads(z) for z in (root/'soul_history').read_text().splitlines()])")
        if traced:text=text.replace('history=[json.loads','trace=[json.loads(x) for x in (root/"bark_trace").read_text().splitlines()] if (root/"bark_trace").exists() else [],history=[json.loads')
        peer.write_text(text)
        classes=[rf,wf,fixture.exits.source.HERE/'PriorCasualty.java',source.hand.HERE/'bark/SoulWatch.java']
        if traced:classes.append(source.hand.HERE/'bark/BarkTrace.java')
        try:r=fixture.live.run(cfg['seed'],f'causal-selection-{index}-{pick}-{wait}',classes,peer,prep)
        except Exception as exc:
            source.files.write(source.HERE/f'CAUSAL_FAILURE_{index}_{pick}_{wait}.json',dict(error=str(exc),cfg=cfg,start=start));return
        r['peer']=source.files.sha(peer)
    r.pop('last',None);r.update(cfg=cfg,spec=spec,start=start,source= r['source'],case=source.files.sha(source.HERE/f'CASE_{index}.json'))
    source.files.write(source.HERE/f'{"TRACE" if traced else "CAUSAL"}_{index}_{pick}_{wait}.json',r)
    print(spec,r['status'],flush=True)
if __name__=='__main__':
    jobs=[(6248,0,0),(6248,0,1),(1955,5,0),(1955,5,1),(5767,4,0),(5767,4,1),(5767,5,0)]
    if sys.argv[1:]==['trace']:jobs=[(6248,0,1,True)]
    with ProcessPoolExecutor(max_workers=2) as pool:list(pool.map(run,jobs))
