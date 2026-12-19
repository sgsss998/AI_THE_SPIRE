"""Recreate the pre-Dash position, then submit real commands to the original game."""
import json
import sys
from ..event_deck_selection import live
from ..registered_enemy_exits import original as cards
from ..registered_three_shapes import source as shapes
from .source import HERE, campaign

def run(follow=None, hp=None):
    case = campaign.read(HERE / 'CASE.json')
    before = case['before']
    hidden, player = before['hidden'], before['player']
    names, relic_ids = before['names'], {name: key for key, name in cards.REL.items()}
    def pile(rows):
        return [[names[row[0]-1], *row[1:]] for row in rows]
    actors = before['rows']['rows']
    if hp is not None:
        actors[2]['hp'] = hp
    commands = ['play 1 2']
    if follow is not None:
        commands.append('end' if follow == 170 else cards.command(follow))
    cfg = dict(index=2076, seed=case['job']['seed'], floor=13, actors=actors,
               stats=before['cash_hp'], base_energy=3, commands=commands,
               held=[[cards.paired.native_relic(relic_ids[key]), int(n)-1] for key,n in before['relics']],
               belt=[None,None], piles=[pile(g) for g in before['piles'][:3]], exhaust=pile(before['exhaust']),
               powers={k.removeprefix('status_').upper():int(v) for k,v in player.items() if k.startswith('status_')},
               energy=int(player['energy']), block=int(player.get('block',0)), turn=int(player['turn'])+1,
               moves=hidden['rows'], ai=hidden['ai'], shuffle=hidden['shuffle'], card=hidden['card'])
    assert all(m['id']=='SENTRY' for m in actors) and not any(before['belt'])
    def prepare(root, display):
        (root / 'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.shapes='+str(root)]
    label = f'{follow or "dash"}' + (f'_hp{hp}' if hp else '')
    peer = shapes.HERE / 'peer.py'
    result = live.run(cfg['seed'], 'sentry2076-'+label,
                      [HERE/'ShapesRoom.java', shapes.HERE/'Trace.java'], peer, prepare)
    result.update(case=campaign.sha(HERE/'CASE.json'), peer=campaign.sha(peer), inputs=cfg)
    campaign.write(HERE/f'RETAIL_{label}.json',result)
    print(label, [(r.get('energy'),[(m['hp'],m['gone']) for m in r.get('actors',[])]) for r in result['rows']],flush=True)

if __name__=='__main__':
    run(int(sys.argv[1]) if len(sys.argv)>1 and sys.argv[1]!='dash' else None,
        int(sys.argv[2]) if len(sys.argv)>2 else None)
