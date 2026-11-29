"""Classify, without removing, each raw mismatch seen in the 315-input development trace."""
from collections import Counter
from .plan import HERE,source


def classify():
    folder=HERE/'bound_grid';c=source.campaign
    fields=c.read(folder/'ELITE_FIELDS.json')
    report=c.read(folder/'ELITE_NATURAL.json')
    assert fields['native']==c.sha(folder/'ELITE_NATURAL.json')
    assert (fields['decisions'],fields['states'],sum(fields['measured_fields'].values()))==(315,316,5604)
    mask=Counter()
    for mismatch in fields['differences']:
        i=mismatch['after_actions'];f=dict(mismatch['fields'])
        held=f.pop('relics')
        original=dict(held['original']);model=dict(held['model'])
        assert original.pop('neowslament')==-2 and model.pop('neowslament')==-1
        assert original==model and [x[0] for x in held['original']]==[x[0] for x in held['model']]
        mask['spent_lament']+=1
        if i in (41,42):
            powers=f.pop('all_living_monster_powers')
            native={'metallicize':8} if i==41 else {'metallicize':8,'weakened':1}
            assert powers==dict(model=[dict(native,asleep=1)],original=[native])
            mask['lagavulin_asleep_tag']+=1
        if i==59:
            assert f.pop('page')==dict(model=9,original=4)
            mask['discard_grid_id']+=1
        if i==315:
            assert mismatch['screen']=='GAME_OVER' and set(f)=={'enemies','enemy_intents','incoming','all_living_monster_powers'}
            board=f.pop('enemies')
            retained=lambda row:[tuple(entity[:4]) for entity in row if entity[1]>0]
            assert retained(board['original'])==retained(board['model'])
            intents=f.pop('enemy_intents')
            assert intents['original']==[['spikeslimem',8],['spikeslimem',8],['acidslimel',3]]
            assert intents['model']==[['spikeslimem',6],['spikeslimem',3],['acidslimel',3]]
            damage=f.pop('incoming')
            assert sum(n*m for n,m in damage['original'])==12 and sum(n*m for n,m in damage['model'])==22
            powers=f.pop('all_living_monster_powers')
            assert powers==dict(original=[{}, {}, {'Split':-1}],model=[{},{}])
            mask['terminal_positions_intents_and_power_projection']+=1
        assert not f,(i,f)
    assert mask=={'spent_lament':275,'lagavulin_asleep_tag':2,'discard_grid_id':1,'terminal_positions_intents_and_power_projection':1}
    counted=Counter(k for row in fields['differences'] for k in row['fields'])
    c.write(folder/'FIELDS_CLASSIFIED.json',dict(seed=report['seed'],edition=fields['signature'],compared_groups=fields['group_checks'],
      counted_differing_groups=sum(counted.values()),states_with_a_difference=len(fields['differences']),fields=dict(counted),categories=dict(mask),
      first_after_action=fields['differences'][0]['after_actions'],registered_inputs=315,natural_loss=True,
      terminal_raw_fields=fields['differences'][-1]['fields'],source=c.sha(folder/'ELITE_FIELDS.json')))
    print(dict(mask))


if __name__=='__main__':classify()
