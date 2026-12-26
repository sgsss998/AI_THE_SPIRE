"""Seal the completed F50 original controls separately from previous or ongoing late-game experiments."""
from .source import HERE,campaign
from . import belt_edition
def run():
    q=campaign.read(HERE/'CULTIST_PAIRED.json')
    if q['waiting'] or q['version']!=belt_edition.interface_signature().state_sha256:raise ValueError('Final pair did not use the frozen candidate')
    gaps=[(r['branch'],z) for r in q['branches'] for z in r['rows'] if z['differences'] or z.get('blocked') is not None]
    if gaps:raise ValueError(gaps)
    names='belt.py belt_edition.py NativeCultists.java NativeCultistBaseCosts.java update_pair.py publish.py original.py cultist_original.py cultist_peer.py cultist_pair.py cultists.py cultist_before.py physical.cpp save_potion.py check_belt.py refresh_original.py rules.py test_endgame.py source.py SUPPLIES.json saved-dex-51.json CULTIST_EDGE.json CULTIST_POSITION.json DISCARD_POSITION.json DEX_AFTER_CULTIST.json CULTIST_PAIRED.json ORIGINAL_RULES.json PUBLISH_TWINS.json'.split()
    files=[*(HERE/n for n in names),*sorted((HERE/'cultist_retail').glob('*.json.gz'))]
    fields=sum(z['checks'] for r in q['branches'] for z in r['rows'])
    states=sum(len(r['rows']) for r in q['branches'])
    count=sum(len(z['corpse_animation']) for r in q['branches'] for z in r['rows'])
    base=HERE.parents[3]
    result=dict(entry='experiments.sa_calibration_round7.development_pairs.three_key_endgame.belt.wrap(parent)',
                signature=q['version'],controlled_originals=sum(1 for _ in (HERE/'cultist_retail').glob('*.gz')),
                paired_states=states,comparison_groups=fields,gameplay_differences=0,corpse_animation_displays=count,
                ordinary_prefix=1318,end='F51 / 7 of 91 HP / actual retained Dexterity Potion / 3 keys',
                tests='python -m unittest experiments.sa_calibration_round7.development_pairs.three_key_endgame.test_endgame',
                files={str(p.relative_to(base)):campaign.sha(p) for p in files})
    campaign.write(HERE/'PUBLISH_CULTISTS.json',result);print({k:v for k,v in result.items() if k!='files'})
if __name__=='__main__':run()
