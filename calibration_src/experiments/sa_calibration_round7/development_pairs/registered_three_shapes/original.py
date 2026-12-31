"""Replay the natural end turn, then take each remaining public input in a fresh original room."""
import json,sys
from . import source
from ..registered_louse_choke import original as louse
from ..event_deck_selection import live
def run(action,loot=False):
    h=source.HERE;q=source.campaign.read(h/'CASE.json');m=source.campaign.read(h/'MOVES.json')['before'];b=q['before'];p=b['player'];names=b['names']
    inv={v:k for k,v in louse.cards.REL.items()};mapped=lambda group:[[names[row[0]-1],*row[1:]] for row in group]
    moves=['end']+([] if action is None else ['end' if action==170 else louse.cards.command(action)])
    cfg=dict(index=q['job']['index'],seed=q['job']['seed'],floor=int(b['stats'][3]),actors=b['rows']['rows'],stats=b['cash_hp'],
        held=[[louse.cards.paired.native_relic(inv[k]),int(n)-1] for k,n in b['relics']],belt=[louse.cards.paired.source.POTIONS.get(k) for k in b['belt'][:2]],
        piles=[mapped(g) for g in b['piles'][:3]],exhaust=mapped(b['exhaust']),powers={k.removeprefix('status_').upper():int(x) for k,x in p.items() if k.startswith('status_')},
        energy=int(p['energy']),block=int(p['block']),turn=int(p['turn'])+1,base_energy=3+sum(k in ('RUNIC_DOME','COFFEE_DRIPPER') for k,_ in b['relics']),
        moves=m['rows'],ai=m['ai'],card=m['card'],shuffle=m['shuffle'],fuse=b['timers'][2],commands=moves)
    if loot:cfg["loot"]=source.campaign.read(h/"LOOT_WORDS.json")["words"]
    def prep(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)));return ['-Dr7.shapes='+str(root)]
    label=('end' if action is None else str(action))+('_loot' if loot else '')
    d=live.run(cfg['seed'],'registered-shapes-'+label,[h/'ShapesRoom.java',h/'Trace.java']+([h/'ShapeLoot.java'] if loot else []),h/'peer.py',prep)
    d.pop('last',None);d.update(inputs=cfg,case=source.campaign.sha(h/'CASE.json'),peer=source.campaign.sha(h/'peer.py'))
    source.campaign.write(h/f'RETAIL_{label}.json',d)
    print(label,[(r['hp'],r.get('energy'),[(m['hp'],m['powers'],m['intent']) for m in r.get('actors',[])],r.get('rewards')) for r in d['rows']],flush=True)
if __name__=='__main__':
    for arg in sys.argv[1:] or ('end','1','3','4','20','22','170'):run(None if arg=='end' else int(arg.split('/')[0]),'/loot' in arg)
