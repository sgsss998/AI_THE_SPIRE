"""Validate every retained original branch, the negative controls and both unchanged historical policies."""
from . import source,original,edition
from ..event_deck_selection.live import R6
from experiments.ordinary_reward_hooks193.audit import RETAIL

def run():
    p=source.HERE
    sig=edition.interface_signature().state_sha256
    records=[]
    variants={}
    for label,(index,hp,poison,specimen) in original.PLANS.items():
        files=[]
        for mode in ('RETAIL','HISTORICAL'):
            path=p/f'{mode}_{label}.json'
            r=source.campaign.read(path)
            assert r['status']=='settled' and r['source']==RETAIL==source.campaign.sha(R6/'game/desktop-1.0.jar')
            fixture=r['fixture_sources']['ThresholdPosition.java']
            variants.setdefault(mode,set()).add(fixture)
            before,after=r['rows'][:2];boss=before['actors'][0]
            assert boss['current_hp']==hp and boss['max_hp']==150
            powers={v['id']:v['amount'] for v in boss['powers']}
            assert powers==({'Split':-1,'Poison':poison} if poison else {'Split':-1})
            assert ('The Specimen' in {v[0] for v in before['relics']})==specimen
            assert before['energy']==0 and after['energy']==(4 if index==759 else 3)
            assert r['at_enemy_turn']['hp']==hp-poison
            split=hp-poison<=75
            assert (r['at_enemy_turn']['next_move']==3)==split
            if split:
                assert [(a['id'],a['current_hp']) for a in after['actors']]==[
                    ('SpikeSlime_L',hp-poison),('SlimeBoss',0),('AcidSlime_L',hp-poison)]
                assert all(w['id']!='Poison' for a in after['actors'] for w in a['powers'])
                assert len(r['rows'])==4 and [x['command'] for x in r['rows'][:-1]]==['end','play 1 0','play 1 2']
                for j,actor in enumerate((0,2),1):
                    assert r['rows'][j]['actors'][actor]['current_hp']-r['rows'][j+1]['actors'][actor]['current_hp']==(7 if index==759 else 6)
            else:assert [a['id'] for a in after['actors']]==['SlimeBoss'] and len(r['rows'])==2
            if mode=='HISTORICAL':
                assert len(r['warmups'])==(1 if index==759 else 4) and boss['move_id']==(2 if index==759 else 3)
            files.append(source.campaign.sha(path))
        records.append(dict(variant=label,post_poison=hp-poison,split=split,evidence=files))
    assert all(len(v)==1 for v in variants.values()) and variants['RETAIL']=={source.campaign.sha(p/'ThresholdPosition.java')}
    neg=source.campaign.read(p/'NEGATIVE.json')
    assert neg['runtime']==sig and len(neg['cases'])==2 and all(all(c['conditions'].values()) for c in neg['cases'])
    for index in (759,1034):
        pair=source.campaign.read(p/f'PAIRED_{index}.json')
        assert pair['runtime']==sig and pair['original']==source.campaign.sha(p/f'HISTORICAL_{index}-native.json')
        assert all('intents_and_damage' in r for r in pair['two_target_strikes'])
        nat=source.campaign.read(p/f'NATURAL_{index}.json')
        assert nat['version']==sig and nat['archive']==source.campaign.sha(p/f'ROUTE_{index}.json.gz')
    source.campaign.write(p/'RESULTS.json',dict(version=sig,retail=RETAIL,controlled_processes=12,
        physical_branches=records,negative_checks=sum(len(c['conditions']) for c in neg['cases']),
        historical_cases=[source.campaign.read(p/f'NATURAL_{i}.json') for i in (759,1034)]))
if __name__=='__main__':run()
