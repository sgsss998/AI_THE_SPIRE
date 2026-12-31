import json,sys
from .source import HERE,campaign
from ..event_deck_selection import live

def run(hp):
    if hp not in (12,24):raise ValueError('Unregistered target HP')
    setup=campaign.read(HERE/'SOURCE.json')
    plan=dict(seed=setup['job']['seed'],piles=setup['piles'],target_hp=hp)
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(plan,display=display)))
        return ['-Dr7.louse='+str(root)]
    result=live.run(plan['seed'],'louse-eviscerate-'+str(hp),[HERE/'EviscerateRoom.java'],HERE/'peer.py',prepare)
    result['start']=plan
    assert len(result['rows'])==3
    campaign.write(HERE/f'ORIGINAL_{hp}.json',result)
    print(hp,[(r['turn'],r['actors'][1]) for r in result['rows']],flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
