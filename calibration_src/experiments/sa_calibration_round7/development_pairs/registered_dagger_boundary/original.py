"""Send the end-turn command in the original engine from the registered seven-body position."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_three_shapes import original as shapes
from ..event_deck_selection import live

HERE = Path(__file__).resolve().parent

def configuration(case):
    before = case['before']
    snapshot = case['before_moves']
    player = before['player']
    current = before['rows']['rows']
    assert before['rows']['physical_order'] == [0,1,-1,2,3,4,-1]
    opening = case['physical_history'][0]['objects']
    slots = [0,1,1,2,3,4,4]
    actors = [dict(current[j], storage_slot=j) for j in slots]
    for pos in (2,6):
        actors[pos].update(hp=0,max=opening[slots[pos]]['max'],block=0,powers={})
    for actor in actors:
        actor['powers'] = {k:v for k,v in actor['powers'].items() if actor['hp'] and k!='MINION_LEADER'}
    names=before['names']
    def pile(group): return [[names[row[0]-1],*row[1:]] for row in group]
    louse=shapes.louse
    relic_ids={v:k for k,v in louse.cards.REL.items()}
    def words(x): return [x[1]%(1<<64), x[2]%(1<<64), x[0]]
    return dict(index=2069,seed=case['job']['seed'],floor=40,actors=actors,stats=before['cash_hp'],
        held=[[louse.cards.paired.native_relic(relic_ids[k]),int(n)-1] for k,n in before['relics']],belt=[None,None],
        piles=[pile(g) for g in before['piles'][:3]],exhaust=pile(before['exhaust']),
        powers={k.removeprefix('status_').upper():int(v) for k,v in player.items() if k.startswith('status_')},
        energy=int(player['energy']),block=int(player['block']),turn=int(player['turn'])+1,base_energy=6,
        moves=[snapshot['rows'][j] for j in slots],ai=words(snapshot['ai']),card=snapshot['card'],
        shuffle=snapshot['shuffle'],hp_rng=words(snapshot['hp']),commands=['end'])
def main():
    old=shapes.source.HERE
    case=shapes.source.campaign.read(HERE/'CASE_2069.json')
    cfg=configuration(case)
    with TemporaryDirectory() as stash:
        stash=Path(stash)
        base=(old/'ShapesRoom.java').read_text().replace('room.monsters.monsters.add(monster(actors.get(j).getAsJsonObject().get("id").getAsString(),-300+180*j))','room.monsters.monsters.add(DaggerPosition.monster(actors.get(j).getAsJsonObject()))')
        base=base.replace('case "ENERGIZED":','case "MINION":return new MinionPower(owner);\n        case "ENERGIZED":')
        base=base.replace('restoreMove(m,plan.','DaggerPosition.restoreMove(m,plan.')
        base=base.replace('AbstractDungeon.aiRng=words(', 'DaggerPosition.finish(plan);AbstractDungeon.aiRng=words(')
        (stash/'ShapesRoom.java').write_text(base)
        trace=(old/'Trace.java').read_text().replace('z.addProperty("id",m.id);','z.addProperty("id",m.id);z.addProperty("identity",DaggerPosition.identity(m));z.addProperty("max",m.maxHealth);')
        (stash/'Trace.java').write_text(trace)
        def prep(root,display):
            (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
            return ['-Dr7.shapes='+str(root)]
        data=live.run(cfg['seed'],'dagger2069',[stash/'ShapesRoom.java',stash/'Trace.java',HERE/'DaggerPosition.java'],old/'peer.py',prep)
    data.pop('last',None)
    data.update(inputs=cfg,physical_case=shapes.source.campaign.sha(HERE/'CASE_2069.json'))
    shapes.source.campaign.write(HERE/'RETAIL_2069.json',data)
    for row in data['rows']:
        print(row['hp'],row['turn'],[(a['identity'],a['id'],a['hp'],a['max']) for a in row['hidden']['actors']])
if __name__=='__main__': main()
