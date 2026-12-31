"""Ensure that false rewards and incorrect model rights fail the original comparison."""
from copy import deepcopy
from . import paired,source

def run():
    cases=source.campaign.read(source.HERE/'PAIRED.json')
    first=next(r for r in cases['branches'] if r['branch']=='gold_mushroom')
    raw=source.campaign.read(source.HERE/'ORIGINAL_gold_mushroom.json')['rows']
    def reject(i,key,edit):
        actual=paired.comparison.retail(raw[i])
        model=deepcopy(first['frames'][i]['state'])
        paired.comparison.compare(model,actual)
        edit(model)
        try:paired.comparison.compare(model,actual)
        except ValueError as exc:
            assert exc.args[0][0]==key,(i,key,exc)
            return True
        raise AssertionError((i,key))
    false={
        'wrong_gold':reject(0,'rewards',lambda s:s['rewards'][0].__setitem__(1,19)),
        'relic_and_potion_swapped':reject(0,'rewards',lambda s:s['rewards'].__setitem__(slice(1,3),s['rewards'][1:3][::-1])),
        'fairy_manually_usable':reject(0,'belt_legal',lambda s:s['belt_legal'][0].__setitem__(0,True)),
        'lost_fairy_after_collecting_dexterity':reject(4,'slots',lambda s:s['slots'].__setitem__(0,'Potion Slot')),
        'wrong_card_received':reject(6,'deck',lambda s:s['deck'].__setitem__(-1,['Prepared',0])),
    }
    source.campaign.write(source.HERE/'NEGATIVE.json',false)
if __name__=='__main__':run()
