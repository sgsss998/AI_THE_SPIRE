"""Verify that specific bad item semantics are rejected by the shared independent comparison."""
from copy import deepcopy
from . import source,paired
def run():
    records=source.campaign.read(source.HERE/'PAIRED.json');first=next(row for row in records['branches'] if row['branch']=='purse_first')
    origin=source.campaign.read(source.HERE/'RETAIL_purse_first.json')['rows']
    results=[]
    for j,label,field,edit in (
        (0,'incorrect reward amount','rewards',lambda s:s['rewards'][0].__setitem__(1,24)),
        (0,'swapped reward rows','rewards',lambda s:s['rewards'].__setitem__(slice(1,3),s['rewards'][1:3][::-1])),
        (1,'wrong balance','stats',lambda s:s['stats'].__setitem__(2,197)),
        (3,'can drink in rewards','belt_legal',lambda s:s['belt_legal'][0].__setitem__(0,True)),
        (3,'potion missing','slots',lambda s:s['slots'].__setitem__(0,'Potion Slot')),
        (6,'wrong permanent card','deck',lambda s:s['deck'].__setitem__(-1,['Strike_G',0])),
        (3,'incorrect relic counter','held',lambda s:s['held'][2].__setitem__(1,4))):
        detail=paired.loot.retail(origin[j]);m=deepcopy(first['frames'][j]['matched'])
        if j:detail.pop('keys',None)
        paired.loot.compare(m,detail); edit(m)
        try:paired.loot.compare(m,detail)
        except ValueError as error:assert error.args[0][0]==field,(j,field,error)
        else:raise AssertionError(label)
        results.append(label)
    source.campaign.write(source.HERE/'NEGATIVE.json',dict(signature=records['signature'],rejected=results))
if __name__=='__main__':run()
