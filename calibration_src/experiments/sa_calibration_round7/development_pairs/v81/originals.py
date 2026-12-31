"""Seal the six original replays on one specific state and action interface."""
from pathlib import Path
from ... import campaign,panache_relics_and_encounters as edition
from ...deep_state.historical_routes.current.build_paths.panache.wide.suite import P as WIDE
HERE=Path(__file__).resolve().parent
def run():
    source_files=[HERE/'ORIGINALS_1_5.json',WIDE/'V81_ORIGINAL6.json']
    result=[]
    for path in source_files:
        doc=campaign.read(path)
        assert doc['edition']==edition.__name__ and doc['signature']==edition.interface_signature().metadata()
        result.extend(doc['cases'])
    assert [r['game'] for r in result]==list(range(1,7)) and len({r['seed'] for r in result})==6
    assert all(r['worker_geometry']['observation']==3446 and r['reason']=='loss' and r['panache']['mismatches']==0 for r in result)
    counts=dict(original_games=len(result),actions=sum(r['inputs'] for r in result),comparisons=sum(r['original_groups'] for r in result),
                countdown_observations=sum(r['panache']['states'] for r in result),naturally_active_countdowns=sum(r['panache']['active'] for r in result))
    specific=campaign.read(HERE/'ORIGINAL_PAIR.json')
    assert specific['tested']==48 and specific['differences']==0 and len(specific['steps'])==7
    out=dict(edition=edition.__name__,signature=edition.interface_signature().state_sha256,
             sources={str(p.relative_to(campaign.HERE)):campaign.sha(p) for p in source_files},natural=counts,
             controlled_panache=dict(states=7,cards=6,checks=48,differences=0),games=result)
    campaign.write(HERE/'SIX_ORIGINALS.json',out)
    print(counts,flush=True)
if __name__=='__main__':run()
