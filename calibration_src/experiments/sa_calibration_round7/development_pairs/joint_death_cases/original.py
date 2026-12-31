import json,sys
from ... import campaign
from ..event_deck_selection.live import run
from .source import HERE

def branch(index,thorns):
    seed=campaign.read(HERE/f'CASE_{index}.json')['job']['seed']
    plan=dict(index=index,thorns=thorns,seed=seed)
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(plan,display=display)))
        return ['-Dr7.thornsplit='+str(root)]
    output=run(seed,f'split-thorns-{index}-{thorns}',[HERE/'ThornsSplit.java'],HERE/'peer.py',prepare)
    output['plan']=plan
    campaign.write(HERE/f'ORIGINAL_{index}_{thorns}.json',output)
    print(index,thorns,[(r['player_hp'],[m['current_hp'] for m in r['actors']]) for r in output['rows']],flush=True)
if __name__=='__main__':
    for arg in sys.argv[1:] or ('566/3','566/0','1054/3','1054/0'):
        branch(*map(int,arg.split('/')))
