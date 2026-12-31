"""Play the earlier lethal Strike on the weak louse in the original game and wait for its fade."""
from copy import deepcopy
import json
from . import source,original
from ..event_deck_selection import live
def run():
    i=4066;h=source.HERE;c=source.campaign.read(h/'cases'/f'{i}.json')
    history=next(x for x in c['causes'] if x['before'][0][1]>0 and x['after'][0][1]==0)
    job,route,_=source.register()[i]
    e,s,f=source.replay(source.parent,job,route['actions'][:history['step']-1])
    b=source.inventory(e,f);cfg=deepcopy(source.campaign.read(h/'RETAIL_4066.json')['inputs'])
    names=b['names']
    mapped=lambda pile:[[names[r[0]-1],*r[1:]] for r in pile]
    player=b['player'];rel={name:k for k,name in original.REL.items()}
    cfg.update(actors=b['rows']['rows'],energy=int(player['energy']),turn=int(player.get('turn',0))+1,
        block=int(player.get('block',0)),stats=b['cash_hp'],piles=[mapped(pile) for pile in b['piles'][:3]],
        exhaust=mapped(original.reader().exhaust(e._source._env)),commands=[original.command(history['action'])],
        belt=[original.paired.source.POTIONS.get(k) for k in b['belt'][:2]],held=[[original.paired.native_relic(rel[k]),n-1] for k,n in b['relics']],
        powers={k.removeprefix('status_').upper():int(v) for k,v in player.items() if k.startswith('status_')})
    assert cfg['actors'][0]['hp']==5 and cfg['actors'][0]['powers']=={'WEAK':1}
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.curl='+str(root)]
    q=live.run(job['seed'],'registered-curl-earlier-weak',[h/'CurlRoom.java'],h/'fade_peer.py',prepare);q.pop('last',None)
    before,after=q['rows']
    assert before['actors'][0]['powers']=={'Weakened':1} and before['actors'][0]['hp']==5 and not before['actors'][0]['gone']
    assert after['actors'][0]['powers']=={} and after['actors'][0]['hp']==0 and after['actors'][0]['gone']
    q.update(inputs=cfg,peer=source.campaign.sha(h/'fade_peer.py'),old_step=history['step'],history=source.campaign.sha(h/'cases'/'4066.json'))
    source.campaign.write(h/'EARLIER_WEAK_4066.json',q)
    print(history['step'],before['actors'][0],after['actors'][0],flush=True)
if __name__=='__main__':run()
