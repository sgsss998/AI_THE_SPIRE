"""Replay three independent real menu actions and compare the original inventory after every click."""
from pathlib import Path
import argparse,json,gzip
from hashlib import sha256
from .capture import JOB,OUT
from .probe import snap
from experiments.sa_calibration_round7.development_pairs.registered_crown_bowl_claim import edition
from experiments.sa_calibration_round7.development_pairs.following_combat.capture import replay,step

def digest(p):return sha256(p.read_bytes()).hexdigest()
RELICS={'Busted Crown':99,'Frozen Egg 2':143,'Kunai':34,'Singing Bowl':167}
def right(row):
    choices=row['options'];cmds=row['commands']
    rights=list(range(110,110+len(choices)))
    if 'skip' in cmds:rights.append(177)
    if 'proceed' in cmds:rights.append(171)
    return rights

def run(folder):
    info=json.loads((folder/'INPUTS.json').read_bytes())
    traj=json.loads((folder/'NATURAL.json').read_bytes())
    assert traj['signature']==edition.interface_signature().state_sha256 and traj['matching_prefix']
    trials=[]
    for name,action in [('bowl',111),('card',110),('skip',177)]:
        path=folder/f'ORIGINAL_{name}.json';text=json.loads(path.read_bytes());real=text['rows']
        assert text['status']=='settled' and text['origin']=='controlled original reward state' and text['game']=='880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b'
        assert [(x['screen'],x['options']) for x in real[:3]]==[('COMBAT_REWARD',['relic','card']),('COMBAT_REWARD',['card']),('CARD_REWARD',['quick slash','bowl'])]
        e,s,f=replay(edition,JOB,info['recorded_prefix'])
        steps=[];ids=(110,110,action)
        assert len(real)==4
        for i,r in enumerate(real):
            if i:
                b=f;f=step(s,f,ids[i-1]);assert not edition.checks.audit_transition(b,ids[i-1],f)
            assert not edition.checks.audit_frame(f) and f.policy_mask==f.supported_actions and not f.action_gaps
            v=snap(f,e)
            assert v['legal']==right(r) and v['page']==r['screen']
            assert (v['hp'],v['max'],v['gold'])==(r['hp'],r['max_hp'],r['gold'])
            assert [i for i,n in v['held']]==[RELICS[x] for x in r['relics']]
            assert v['deck']==r['deck'] and all(x=='Potion Slot' for x in r['belt'])
            assert list(f.state.vector[17:19])==[0,0]
            kinds={2:'relic',15:'card',1:'quick slash',14:'bowl'}
            selectable=[kinds[int(q[0])] for q in v['vrows'] if q[-1]]
            preview=[q for q in v['vrows'] if not q[-1]]
            assert selectable==r['options'],(name,i,selectable,r['options'])
            assert preview==([[1,261,0,0,1,0]] if (name,i)==('skip',3) else []),(name,i,preview)
            steps.append(dict(actual=r.get('sent'),page=f.page,options=r['options'],legal=v['legal'],hp=r['hp'],max_hp=r['max_hp'],
                              gold=r['gold'],deck=len(v['deck']),physical= v['vrows']))
        trials.append(dict(branch=name,source=digest(path),frames=steps))
    assert traj['actions']==336 and traj['reason']=='loss' and traj['floor']==14 and not traj['first_partial'] and not traj['first_semantic']
    assert digest(folder/'ROUTE_322.json.gz')==traj['route']
    result=dict(index=322,source='installed original desktop game; controlled reward room reconstructed after 35 gold',
                three_actual_game_processes=True,whole_game_original=False,edition=traj['signature'],trials=trials,natural=traj,
                previous_public_state=info['stop'])
    (folder/'VERIFIED.json').write_text(json.dumps(result,indent=2)+'\n')
    print([(q['branch'],q['frames'][-1]['legal']) for q in trials],flush=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--folder',type=Path,default=OUT);run(parser.parse_args().folder)
