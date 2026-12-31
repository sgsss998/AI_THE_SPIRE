"""Have the real Looter die and drop its gold, then claim both purses and each alternative card or Bowl."""
import json,sys
from tempfile import TemporaryDirectory
from pathlib import Path
from .capture import HERE,campaign
from ..event_deck_selection.live import run
from ..registered_bandit_mask_loot import source as template

def controls():
    peer=(template.HERE/'peer.py').read_text()
    begin=peer.index("                choices=g.get('choice_list',[])")
    end=peer.index("                if item not in event",begin)
    peer=peer[:begin]+"""                hand=[c['id'] for c in combat.get('hand',[])]
                if screen!='NONE' or 'play' not in commands or hand!=['Strike_G']:continue
                item=dict(page=screen,enemies=[m['id'] for m in combat['monsters']],cmd='play 1 0')
"""+peer[end:]
    target="            elif label=='mask':"
    assert peer.count(target)==1
    return peer.replace(target,"""            elif label in ('ordinary','returned'):
                kind='GOLD' if label=='ordinary' else 'STOLEN_GOLD'
                candidates=[j for j,row in enumerate(frame['rewards'] or []) if row['reward_type']==kind]
                if len(candidates)!=1:return finish('failed',(label,frame))
                cmd='choose '+str(candidates[0])
"""+target)
def trial(i,name):
    case=campaign.read(HERE/f'INPUT_{i}.json');paths={
        'bowl':['returned','card','back','ordinary','card','bowl','potion','leave'],
        'card':['ordinary','potion','card','take0','returned','leave'],
        'pass':['leave']}
    actions=paths.get(name,['card',name,'returned','ordinary','potion','leave'])
    if not any(item['kind']=='POTION' for item in case['physical']):
        actions=[a for a in actions if a!='potion']
    cfg=dict(case,seed=str(case['job']['seed']),choices=actions)
    def prepare(root,display):
        (root/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.bowlpurse='+str(root)]
    with TemporaryDirectory() as t:
        peer=Path(t)/'peer.py';peer.write_text(controls())
        result=run(case['job']['seed'],f'looter-bowl-{i}-{name}',[HERE/'ReturnedPurse.java'],peer,prepare)
        result.update(controls=campaign.sha(peer),registered_source=campaign.sha(HERE/f'INPUT_{i}.json'),plan=actions)
    dest=HERE/f'ORIGINAL_{i}_{name}.json';campaign.write(dest,result)
    print(i,name,result['rows'][0]['options'],result['rows'][-1]['hp'],result['rows'][-1]['gold'],flush=True)
if __name__=='__main__':
    i=int(sys.argv[1])
    for name in sys.argv[2:] or ('bowl','card','pass'):trial(i,name)
