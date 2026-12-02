import sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_repeat_black_star import paired as parent
from ...linked_loot import bottle
from . import candidate
from .source import HERE,files,elite
standard=bind(parent.run,HERE=HERE,candidate=candidate)
def run(mode):
    standard(3934,mode)
    p=HERE/f'PAIRED_3934_{mode}.json';r=files.read(p);d=files.read(HERE/'INPUT_3934.json')
    orig=files.read(HERE/f'ORIGINAL_3934_{mode}.json');e,s,f=elite.loot.replay(candidate,d['job'],d['inputs'][:-1]);f=elite.loot.step(s,f,d['inputs'][-1])
    for j,row in enumerate(orig['rows']):
        ids=e._source._backend.CARD_IDS
        bound=[[k,ids[c[0]-1]] for k,c in enumerate(bottle.observer().deck(e._source._env)) if c[3]]
        r['checks'].append(dict(stage='bottled attack remains attached to its permanent slot',want=[row['bottled']],got=bound,equal=bound==[row['bottled']]))
        if not row.get('cmd'):break
        cmd=row['cmd'];aid=177 if cmd=='skip' else 110+int(cmd.split()[1])
        if not f.supported_actions[aid]:break
        f=elite.loot.step(s,f,aid)
    r['first']=next((c for c in r['checks'] if not c['equal']),None);r['matched']=r['matched'] and r['first'] is None
    files.write(p,r);print(mode,r['matched'],r['first'],flush=True)
if __name__=='__main__':
    for m in sys.argv[1:]:run(m)
