"""Independent positive/negative controls for the blocked wallet, acquired relic, preview and actual gain."""
from copy import deepcopy
import json
from ...background_native.offscreen_probe import RETAIL
from . import edition,original,paired,source


def unblocked_original():
    path=source.HERE/'RETAIL_UNBLOCKED_GOLD.json'
    j,config=original.config(5783)
    assert config['held']==[['Ectoplasm',0]]
    config=dict(config,held=[['SnakeRing',0]])
    fixture=original.chest_fixture.HERE/'RelicOffer.java'
    def prepare(root,display):
        (root/'start').write_text(json.dumps(config))
        (root/'plan').write_text(json.dumps(dict(display=display,floor=9,choices=['gold'])))
        return ['-Dspire.r7.relicOffer='+str(root/'start')]
    if not path.exists():
        observation=original.live.run(j['seed'],'unblocked-gold-control',[fixture],source.HERE/'peer.py',prepare)
        observation.update(initial=config,job=j)
        source.campaign.write(path,observation)
    trial=source.campaign.read(path)
    assert trial['source']==RETAIL and trial['initial']==config
    assert trial['fixture_sources'][fixture.name]==source.campaign.sha(fixture)
    before,after=trial['rows']
    assert before['options']==['gold','relic','sapphire_key'] and before['gold']==99
    assert after['options']==['relic','sapphire_key'] and after['gold']==145
    return source.campaign.sha(path)


def mutations():
    cases=[('chest_gold',1,'awarded 46 gold',lambda r:r.update(gold=r['gold']+46)),
           ('bowl',2,'missing bowl choice',lambda r:r['options'].pop()),
           ('bowl',3,'failed to raise max HP',lambda r:r.update(max_hp=r['max_hp']-2)),
           ('before_bowl',1,'bowl before pickup',lambda r:r['options'].append('bowl')),
           ('egg',2,'lost upgraded preview',lambda r:r['cards'][0].__setitem__(1,0)),
           ('egg',3,'missed Ceramic Fish',lambda r:r.update(gold=r['gold']-9)),
           ('before_egg',2,'retroactive upgrade',lambda r:r['deck'][-1].__setitem__(1,1)),
           ('cash_key_settled',2,'lost sapphire key',lambda r:r['keys'].__setitem__(2,False)),
           ('egg_second',2,'extra drink',lambda r:r['belt_permissions'][0].__setitem__(1,True))]
    results=[]
    records={name:paired.run(name) for name in {row[0] for row in cases}}
    for name,index,description,change in cases:
        row=source.campaign.read(source.HERE/f'ORIGINAL_{name}.json')['rows'][index]
        native=deepcopy(row);change(native);assert row!=native
        try:paired.compare(records[name]['checked'][index],native)
        except ValueError as ex:results.append(dict(negative=description,rejected_field=ex.args[0][0]))
        else:raise AssertionError(description)
    return results

def main():
    wallet=unblocked_original()
    rejected=mutations()
    source.campaign.write(source.HERE/'NEGATIVES.json',dict(signature=edition.interface_signature().state_sha256,
                         unblocked_gold=wallet,original_wallet=[99,145],rejected=rejected))
    print('Unblocked original +46; negatives',len(rejected),flush=True)
if __name__=='__main__':main()
