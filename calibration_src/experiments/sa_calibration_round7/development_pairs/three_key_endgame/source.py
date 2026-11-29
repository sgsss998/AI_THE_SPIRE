"""Replay the archived ordinary start and preserve the exact late-boss resources at every turn."""
from pathlib import Path
from hashlib import sha256
from ... import campaign
from ...deep_state.natural.run import fingerprint
from ...deep_state.historical_routes.current.build_paths.late_branches import search,second,panache_search
from ...deep_state.historical_routes.current.build_paths.late_branches.port import public,HERE_OUT as EXISTING
from ...deep_state.endgame_search import tournament as sim
from ...combat_edges.last_stops.choices.session import cards
from ..combined_hand_and_sear import edition
from ..fixed_hand_bottles.session import reader
from ...shop_range.audit import POT
from ...death_family import session as corpses
HERE=Path(__file__).resolve().parent

def current(e,f):
    env=e._source._env;v=f.state.vector;ids=e._source._backend.CARD_IDS
    b=corpses.r3.ordinary.observer().inspect(env) if env.done==False or v[7] else None
    snap=public(f)
    if v[7]:
        physical=cards(e);piles=[[(ids[c[0]-1],c[1],c[2],c[4],c[6]) for c in pile] for pile in physical[:3]]
        snap.update(turn=reader().position(env)[2],resources=reader().position(env)[:2],held=[POT.get(w) for w in v[17:17+int(v[16])]],
                    hand=piles[0],draw=piles[2],discard=piles[1],monsters=b['rows'] if b else None,
                    scene=e._raw.choice_metadata['selection']['task_name'])
    return snap
def route(source='full-catalyst.json'):
    original=campaign.read(EXISTING/source);line=original['actions'];seed=original['seed']
    e,s,f=sim.at(edition,seed,[]);h=sha256();snapshots=[];prev=None;stop=None;full=[]
    for idx,a in enumerate([*line,None]):
        if idx>=1150 and f.state.vector[7] and f.state.vector[3]>=49:
            turns=reader().position(e._source._env)[2]
            mark=(int(f.state.vector[3]),turns,int(f.state.vector[0]),tuple(f.state.vector[17:22]),tuple(f.state.vector[1097:1100]))
            if mark!=prev or a is None:snapshots.append(dict(index=idx,**current(e,f)));prev=mark
        if a is None:break
        if not f.supported_actions[a]:
            stop=dict(index=idx,action=a,**public(f));break
        h.update(fingerprint(f));f=sim.step(s,f,a);full.append(a)
    result=dict(source=source,source_sha=campaign.sha(EXISTING/source),edition=edition.interface_signature().state_sha256,
            seed=seed,retained_actions=len(full),trace=h.hexdigest(),snapshots=snapshots,stop=stop,end=public(f))
    campaign.write(HERE/('REPLAY_'+Path(source).stem+'.json'),result)
    print(source,len(full),result['end'],stop,flush=True)
    return result
if __name__=='__main__':
    import sys
    for path in sys.argv[1:] or ['full-catalyst.json','twin-first.json','wraith_form-opening.json']:route(path)
