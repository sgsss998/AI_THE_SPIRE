import json,sys
from ..event_deck_selection import live
from ..bowl_doll_followups.source import relic_class as shared_relic_class
from .source import HERE,campaign,old

def relic_class(name):
    return 'Boot' if name=='THE_BOOT' else shared_relic_class(name)

PLANS={'759-native':(759,78,3,False),'759-above':(759,78,2,False),'759-below':(759,78,4,False),
       '1034-native':(1034,61,0,True),'1034-without-specimen':(1034,61,0,False),'1034-poison':(1034,61,2,True)}
def run(label):
    i,hp,poison,specimen=PLANS[label]
    c=campaign.read(old.HERE/f'CASE_{i}.json')
    items=c['before'][-1]['frame']['relics']
    held=[relic_class(n) for n,_ in items if n!='THE_SPECIMEN' or specimen]
    args=dict(index=i,seed=c['job']['seed'],hp=hp,poison=poison,held=held,split=hp-poison<=75)
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(args,display=display)))
        return ['-Dr7.split.threshold='+str(root)]
    result=live.run(args['seed'],'boss-threshold-'+label,[HERE/'ThresholdPosition.java'],HERE/'peer.py',prepare)
    result.update(plan=args,peer=campaign.sha(HERE/'peer.py'))
    campaign.write(HERE/f'RETAIL_{label}.json',result)
    print(label,result['rows'][0]['actors'][0]['intent'],result['at_enemy_turn'],[(x['id'],x['current_hp']) for x in result['rows'][1]['actors']],flush=True)
if __name__=='__main__':
    for label in sys.argv[1:] or PLANS:run(label)
