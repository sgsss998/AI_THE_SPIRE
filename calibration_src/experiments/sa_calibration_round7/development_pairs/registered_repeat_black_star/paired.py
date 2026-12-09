"""Compare original reward menus, all action rights, physical assets and both directions of the two pickups."""
import sys
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_elite_generation import pair as baseline
from . import candidate
from .source import HERE,files

def run(i,branch):
    frames=[]
    def advance(session,frame,action):
        after=baseline.loot.step(session,frame,action)
        frames.append(after)
        return after
    recorder=SimpleNamespace(replay=baseline.loot.replay,step=advance)
    trial=bind(baseline.run,HERE=HERE,candidate=candidate,loot=recorder)
    trial(i,branch)
    path=HERE/f'PAIRED_{i}_{branch}.json';result=files.read(path);original=files.read(HERE/f'ORIGINAL_{i}_{branch}.json')
    for row,f in zip(original['rows'],frames):
        rights=row['commands'];buttons=set()
        if 'choose' in rights:buttons.update(range(110,110+len(row['options'])))
        if 'proceed' in rights:buttons.add(171)
        if 'skip' in rights:buttons.add(177)
        if 'potion' in rights:
            for j,p in enumerate(row['belt']):
                if p[2]:buttons.add(105+j)
                if p[1]:buttons.add(70+j)
        for label,want,got in [('all decision buttons',sorted(buttons),[j for j,yes in enumerate(f.supported_actions) if yes]),
                              ('unverified actions',[],list(f.action_gaps))]:
            result['checks'].append(dict(stage=label,want=want,got=got,equal=want==got))
    result['first']=next((c for c in result['checks'] if not c['equal']),None)
    result['matched']=result['matched'] and result['first'] is None and len(frames)==len(original['rows'])
    files.write(path,result)
    print('all actions',i,branch,result['matched'],result['first'],flush=True)

if __name__=='__main__':
    for i in map(int,sys.argv[1:]):
        for b in ('forward','reverse'):run(i,b)
