"""Enter the physical A20 position and play the recorded card and a concrete follow-up."""
import json,sys
from . import source
from ..registered_enemy_exits import original as cards
from ..event_deck_selection import live
FOLLOW={2484:24,2601:11,3311:14,2076:30,4741:11}
def run(i,settled=True,control=False):
    h=source.HERE;old=source.previous.HERE/'cases'/f'{i}.json'
    ref=source.campaign.read(old);e,s,f=source.before(i);b=source.inventory(e,f);names=b['names'];inv={v:k for k,v in cards.REL.items()}
    p=b['player'];mapped=lambda rows:[[names[r[0]-1],*r[1:]] for r in rows]
    cfg=dict(index=i,seed=ref['job']['seed'],floor=b['stats'][3],actors=b['rows']['rows'],stats=b['cash_hp'],
        held=[[cards.paired.native_relic(inv[k]),n-1] for k,n in b['relics']],belt=[cards.paired.source.POTIONS.get(k) for k in b['belt'][:2]],
        piles=[mapped(z) for z in b['piles'][:3]],exhaust=mapped(cards.reader().exhaust(e._source._env)),shuffle=b['shuffle_words'],
        powers={k.removeprefix('status_').upper():int(val) for k,val in p.items() if k.startswith('status_')},energy=int(p.get('energy',0)),
        block=int(p.get('block',0)),turn=int(p.get('turn',0))+1,commands=[cards.command(ref['last']),cards.command(FOLLOW[i])],settled=settled)
    if control:
        target=next(m for m in cfg['actors'] if m['powers'].get('CHOKED'))
        target['hp']=4
    if i==4741:cfg['commands']=cfg['commands'][:1]
    label=str(i)+('_control' if control else '')+('' if settled else '_early')
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.choke='+str(root)]
    result=live.run(cfg['seed'],'choke-'+label,[h/'ChokeRoom.java'],h/'peer.py',prepare);result.pop('last',None)
    result.update(inputs=cfg,old_case=source.campaign.sha(old),peer=source.campaign.sha(h/'peer.py'))
    source.campaign.write(h/f'RETAIL_{label}.json',result)
    print(label,[(r['energy'],[(m['hp'],m['block'],m['powers']) for m in r['actors']]) for r in result['rows']],flush=True)
if __name__=='__main__':
    for arg in sys.argv[1:] or map(str,source.TARGETS):
        parts=arg.split('/');run(int(parts[0]),'early' not in parts,'control' in parts)
