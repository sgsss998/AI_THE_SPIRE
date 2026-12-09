from . import source
from ..event_deck_selection import live
from ..bowl_doll_followups import paired
from ..fixed_hand_bottles.session import reader
from ...shop_range.audit import REL
import json,sys
FOLLOW={1114:30,2261:11,2687:20,3086:0,4066:30,4759:20}
def command(a):
    slot=a%10+1
    return 'play '+str(slot)+((' '+str(a//10-1)) if a>=10 else '')
def run(i,control=False):
    h=source.HERE;c=source.campaign.read(h/'cases'/f'{i}.json');b=c['before'];job,route,_=source.register()[i]
    names=b['names'];inv={name:k for k,name in REL.items()}
    pp=b['player'];powers={k.removeprefix('status_').upper():int(v) for k,v in pp.items() if k.startswith('status_')}
    mapped=lambda seq:[[names[r[0]-1],*r[1:]] for r in seq]
    e,s,f=source.replay(source.parent,job,route['actions'][:-1]);exhaust=reader().exhaust(e._source._env)
    cfg=dict(index=i,seed=job['seed'],floor=b['stats'][3],actors=b['rows']['rows'],stats=b['cash_hp'],held=[[paired.native_relic(inv[k]),n-1] for k,n in b['relics']],
        belt=[paired.source.POTIONS.get(k) for k in b['belt'][:2]],piles=[mapped(p) for p in b['piles'][:3]],exhaust=mapped(exhaust),
        energy=int(pp['energy']),block=int(pp.get('block',0)),turn=int(pp.get('turn',0))+1,powers=powers,
        commands=[command(c['last']),command(FOLLOW[i])])
    if control:
        assert i==1114
        cfg['actors'][0]['hp']=7;cfg['actors'][1]['hp']=8
    label=str(i)+('_threshold' if control else '')
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.curl='+str(root)]
    result=live.run(job['seed'],f'registered-curl-{label}',[h/'CurlRoom.java']+([h/'PriorCasualty.java'] if any(not m['hp'] for m in cfg['actors']) else []),(h/'prior_peer.py' if any(not m['hp'] for m in cfg['actors']) else h/'native_peer.py'),prepare);result.pop('last',None)
    result.update(index=i,case=source.campaign.sha(h/'cases'/f'{i}.json'),peer=source.campaign.sha((h/'prior_peer.py' if any(not m['hp'] for m in cfg['actors']) else h/'native_peer.py')),inputs=cfg)
    source.campaign.write(h/f'RETAIL_{label}.json',result)
    print(i,[(r.get('cmd'),[(m['name'],m['hp'],m['block'],m['powers'].get('Curl Up')) for m in r['actors']]) for r in result['rows']],flush=True)
if __name__=='__main__':
    if sys.argv[1:]==['threshold']:run(1114,True)
    else:
        for i in map(int,sys.argv[1:]) if sys.argv[1:] else FOLLOW:run(i)
