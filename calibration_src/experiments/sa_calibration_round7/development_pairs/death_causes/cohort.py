"""Reproduce every registered v78 death boundary from its recorded process state."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from collections import Counter
from . import classify
from ..death_survey import survey
from ..following_combat.capture import step
from ... import campaign,returned_shop_and_card_identity as version
from ...episode import fingerprint
from ..v77 import campaign as trial

HERE=Path(__file__).parent
SOURCE=HERE.parent/'v78/previously_flagged'
V76=HERE.parent/'process-recheck-v57-10000-v76'

def register():
    result={}
    for name,folder in [('v76',V76),('v78',SOURCE)]:
        rows=[campaign.read(f) for f in sorted(folder.glob('[0-9]*.json'),key=lambda p:int(p.stem))]
        assert len(rows)==len({r['job']['seed'] for r in rows})
        result[name]=dict(total=len(rows),death=[r['job']['index'] for r in rows if 'death_boundary_unknown' in (r['after']['cause'] or [])],
                          reason_totals=dict(Counter(','.join(r['after']['cause'] or []) or r['after']['reason'] for r in rows)),
                          manifest_sha256=campaign.sha(folder/'manifest.json'))
    return result

def replay(job,inputs,expected):
    n=expected['actions'];cfg=job['process_rng']
    if len(inputs)<n:return
    e=version.make_engine(process_words=cfg['initial_words'],purchase_sound=cfg['shop_pitch'])
    s=version.make_session(e); f=s.reset(job['seed']);h=sha256();history=[];frames=[]
    for idx,a in enumerate(inputs[:n]):
        h.update(fingerprint(f))
        if not f.supported_actions[a]:return
        last=f
        before=survey.state(e,f) if idx==n-1 else None
        f=step(s,f,a)
        old,lastv=last.state.vector,f.state.vector
        if lastv[7] and old[3:6]==lastv[3:6] and lastv[3]==expected['floor']:
            for pos in range(5):
                b=993+52*pos
                if old[b]==lastv[b] and old[b+2]==lastv[b+2] and old[b+1]>0 and lastv[b+1]==0:
                    history.append(dict(step=idx+1,action=a,slot=pos,id=lastv[b],maximum=old[b+2],
                        combat_turn=old[902],old_row=old[b:b+52],new_row=lastv[b:b+52],player_before=old[900:903]))
        if idx==n-1:
            after=survey.state(e,f)
            sel=e._raw.choice_metadata['selection']
            card=None
            if 0<=a<60 and a%10<len(before['piles'][0]):card=e._source._backend.CARD_IDS[before['piles'][0][a%10][0]-1]
            frames=[before,after]
    h.update(fingerprint(f))
    if expected['trace']!=h.hexdigest():return
    return dict(history_revision=1,seed=job['seed'],index=job['index'],job=job,prefix=inputs[:n],floor=expected['floor'],steps=n,trace=h.hexdigest(),
                stop_cause=expected['cause'],selection=sel['task_name'],selection_active=sel['combat_select_active'],physical_history=history,
                last_action=inputs[n-1],played=card,last_before=frames[0],last_after=frames[1])

def one(i):
    path=HERE/'cases'/f'{i}.json'
    if path.exists() and campaign.read(path).get('history_revision')==1:return i
    record=campaign.read(SOURCE/f'{i}.json');job=record['job'];exp=record['after'];j=job['process_rng']
    old=survey.HERE/'cases'/f'{i}.json'
    inputs=campaign.read(old)['prefix'] if old.exists() else survey.archive(i//100)[job['seed']]
    got=replay(job,inputs,exp)
    if got is None:
        _, line = trial.worker(job, version.__name__, 2000)
        out = json.loads(line)
        assert out['trace_sha256']==exp['trace'],(i,'policy trace changed')
        got=replay(job,out['actions'],exp)
    assert got is not None,(i,'physical replay mismatch')
    got['source_file_sha256']=campaign.sha(SOURCE/f'{i}.json')
    got['primary']=classify.primary(got)
    campaign.write(path,got)
    print(i,got['primary'],flush=True)
    return i

def main():
    registered=register();campaign.write(HERE/'REGISTERED.json',registered)
    ids=registered['v78']['death']
    assert len(ids)==len(set(ids))
    with ProcessPoolExecutor(2) as pool:
        assert set(pool.map(one,ids))==set(ids)
    classify.report(HERE)
if __name__=='__main__':main()
