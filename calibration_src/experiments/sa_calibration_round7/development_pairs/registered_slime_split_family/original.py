"""Run registered pre-split positions on the original retail jar with their real hands and relics."""
import argparse,json
from concurrent.futures import ProcessPoolExecutor
from ..event_deck_selection import live
from ..registered_enemy_exits import original as cards
from ..registered_three_shapes import source as shapes
from .source import HERE,campaign

ENERGY={'SOZU','ECTOPLASM','PHILOSOPHERS_STONE','CURSED_KEY','RUNIC_DOME'}

def run(task):
    index,control=task
    path=HERE/f'CASE_{index}.json'
    case=campaign.files.read(path);b=case['before'];m=b['hidden'];p=b['player']
    assert case['action']==170 and len(b['rows']['rows'])==1
    actors=b['rows']['rows'];hp=actors[0]['hp']
    if control:
        assert index==5442 and hp==78 and actors[0]['powers']=={'POISON':5}
        actors[0]['hp']=81
    def pile(arr):return [[b['names'][c[0]-1],*c[1:]] for c in arr]
    ids={v:k for k,v in cards.REL.items()}
    cfg=dict(seed=case['job']['seed'],index=index,floor=int(b['stats'][3]),actors=actors,stats=b['cash_hp'],
             held=[[cards.paired.native_relic(ids[k]),int(n)-1] for k,n in b['relics']],
             belt=[cards.paired.source.POTIONS.get(x) for x in b['belt'][:4 if any(n=='POTION_BELT' for n,_ in b['relics']) else 2]],
             piles=[pile(g) for g in b['piles'][:3]],exhaust=pile(b['exhaust']),commands=['end'],
             powers={k.removeprefix('status_').upper():int(v) for k,v in p.items() if k.startswith('status_')},
             energy=int(p.get('energy',0)),block=int(p.get('block',0)),turn=int(p['turn'])+1,
             base_energy=3+sum(n in ENERGY for n,_ in b['relics']),move=m['rows'][0]['move_name'],
             ai=m['ai'],card=m['card'],shuffle=m['shuffle'])
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.shapes='+str(root)]
    suffix=f'{index}'+('_above' if control else '')
    result=live.run(cfg['seed'],'slime-family-'+suffix,[HERE/'ShapesRoom.java',shapes.HERE/'Trace.java'],shapes.HERE/'peer.py',prepare)
    result.update(case=campaign.files.sha(path),inputs=cfg,peer=campaign.files.sha(shapes.HERE/'peer.py'))
    campaign.files.write(HERE/f'RETAIL_{suffix}.json',result)
    return suffix,[[m['id'],m['hp']] for m in result['rows'][-1]['actors']]

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('cases',nargs='+');parser.add_argument('--workers',type=int,default=1)
    args=parser.parse_args()
    with ProcessPoolExecutor(args.workers) as pool:
        for output in pool.map(run,[(int(x.split('_')[0]),'_' in x) for x in args.cases]): print(output,flush=True)
