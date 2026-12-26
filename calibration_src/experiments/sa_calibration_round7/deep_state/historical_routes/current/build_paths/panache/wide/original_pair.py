"""Play the six actual original card inputs on the wide model and verify every trigger boundary."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import json,gzip
from experiments.sa_calibration_round7.death_family.thief_rewards.observation.build import build
from ....first import read,write,CARD
from ....automaton.verify import step
from . import fixture,edition
P=Path(__file__).resolve().parent
def run():
    archive=P.parent/'VANILLA.json.gz'
    with gzip.open(archive) as data:rows=json.load(data)['rows']
    out=[]
    with TemporaryDirectory() as tmp:
        ext=build(tmp,P/'controlled.cpp','_r7_panache_wide_check')
        e,s,f=fixture.arrive(edition,ext)
        for i,row in enumerate(rows):
            game=row['snapshot']['game_state']['combat_state'];v=f.state.vector
            native_counter=next((p['amount'] for p in game['player']['powers'] if p['id']=='Panache'),0)
            observed=[(x['current_hp'],x['block']) for x in game['monsters']]
            actual=[(v[j+1],v[j+3]) for j in (993,1045,1097)]
            fields=dict(counter=(native_counter,v[3445]),damage=(10 if native_counter else 0,v[974]),
                         energy=(game['player']['energy'],v[901]),block=(game['player']['block'],v[900]),
                         physical_enemies=(observed,actual),hand=([c['id'].upper() for c in game['hand']],
                             [CARD[int(v[1253+6*j])] for j in range(10) if v[1253+6*j]]))
            command=row['command'];a=None
            if command:
                a=int(command.split()[1])-1
                fields['played_card']=(game['hand'][a]['id'].upper(),CARD[int(v[1253+6*a])])
                assert f.supported_actions[a]
            differences=[k for k,(expected,model) in fields.items() if expected!=model]
            out.append(dict(state=i,action=a,fields=fields,differences=differences))
            if a is not None:f=step(s,f,a)
    write(P/'ORIGINAL_PAIR.json',dict(archive=sha256(archive.read_bytes()).hexdigest(),steps=out,
          tested=sum(len(r['fields']) for r in out),differences=sum(len(r['differences']) for r in out)))
    assert not any(x['differences'] for x in out),[(x['state'],x['differences']) for x in out]
    print('Seven separate original/model states and six identical original actions matched.')
if __name__=='__main__':run()
