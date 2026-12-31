"""Take the same public inputs as each original branch, checking every wheel decision and physical discard."""
from pathlib import Path
import sys
from . import source,candidate,session
from .original import HERE,files
from ..registered_elite_generation import pair as old
from ..registered_bowl_following import session as supplies

def check(branch):
    native=HERE/f'ORIGINAL_{branch}.json';record=files.read(native)
    e,s,f=source.prepare(candidate);checks=[];snapshots=[]
    def compare(name,real,model):
        checks.append(dict(field=name,original=real,model=model,same=real==model))
    for n,r in enumerate(record['rows']):
        v=f.state.vector
        stage={'play':0,'spin':1,'prize?':2,'leave':3}.get(r['choice'])
        legal=source.legal(f)
        compare('page',r['screen'],'MAP' if v[6]==5 else 'EVENT' if v[6]==1 else str(v[6]))
        compare('hp/max/gold/floor',[r['hp'],r['max_hp'],r['gold'],r['floor']],list(v[:4]))
        compare('potion ids',[a[0] for a in r['belt']],[old.chest.POTIONS.get(int(k),'Potion Slot') for k in v[17:17+int(v[16])]])
        compare('permanent deck',r['deck'],[[e._source._backend.CARD_IDS[k-1],u] for k,u in supplies.GAME.deck(v)])
        ids=old.chest.core_pools()[0]
        compare('all relics',r['relics'],[[ids[old.chest.REL[k]],counter-1] for k,counter in supplies.GAME.relics(v)])
        if stage is not None:
            want={110}|{105+j for j,item in enumerate(r['belt']) if item[2]}|{70+j for j,item in enumerate(r['belt']) if item[1]}
            compare('all wheel actions',sorted(want),legal)
            compare('wheel stage',[2,stage],list(v[2968:2970]))
            compare('state page',session.PAGES[stage],f.page)
            compare('action gaps',[],list(f.action_gaps))
            if r.get('wheel'):
                want=list(map(int,r['wheel'][:3]))
                compare('misc RNG',want,list(session.words(e)))
        snapshots.append(dict(page=f.page,hp=v[0],legal=legal,engine_steps=f.engine_steps,physical_phase=source.old.probe().phase(e._source._env),
                              misc=session.words(e),raw=e._raw.packet_sha256))
        if r['cmd'] is None:break
        action=105 if r['cmd']=='potion discard 0' else 110
        previous=f;f=source.step(s,f,action)
        compare('frame audit',[],list(candidate.checks.audit_frame(f)))
        compare('transition audit',[],list(candidate.checks.audit_transition(previous,action,f)))
    first=next((z for z in checks if not z['same']),None)
    out=dict(branch=branch,native=files.sha(native),signature=candidate.interface_signature().state_sha256,
             matched=first is None,first=first,checks=checks,states=snapshots)
    files.write(HERE/f'PAIRED_{branch}.json',out)
    print(branch,not first,first,flush=True)
    return out
if __name__=='__main__':
    for name in sys.argv[1:]:check(name)
