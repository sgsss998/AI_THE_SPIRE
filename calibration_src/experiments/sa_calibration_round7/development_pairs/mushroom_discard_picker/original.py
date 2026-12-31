import json,sys
from pathlib import Path
from ..event_deck_selection import live
from ..incense_elite_reward import original as incense,edition as parent
from ... import campaign

HERE=Path(__file__).resolve().parent
SOURCE=incense.HERE/'SUCCESSOR.json'
def original(position):
    case=campaign.read(SOURCE);seed=case['job']['seed'];opening=case['frames'][0]['frame']
    names=parent.make_engine()._source._backend.CARD_IDS
    piles=[[dict(name=names[c[0]-1],upgraded=c[2],occurrence=c[1]) for c in cards] for cards in opening['piles'][:3]]
    plan=dict(seed=seed,position=position,piles=piles,source=campaign.sha(SOURCE))
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(plan,display=display)))
        return ['-Dr7.mushrooms='+str(root)]
    data=live.run(seed,f'mushroom-memory-{position}',[HERE/'MushroomMemory.java'],HERE/'peer.py',prepare)
    data['plan']=plan
    campaign.write(HERE/f'RETAIL_{position}.json',data)
    print(position,len(data['rows']),[c[0] for c in data['rows'][-1]['hand']],flush=True)
if __name__=='__main__':
    for pos in map(int,sys.argv[1:]) if sys.argv[1:] else range(6):original(pos)
