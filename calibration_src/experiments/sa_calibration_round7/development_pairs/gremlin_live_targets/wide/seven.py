"""Check the previous seven-position target contract and pass-through behavior for other encounters."""
from .archive import HERE,campaign
from . import edition,physical,compare
from ..position import position
from ...gremlin_second_summon import audit
from ...following_combat.capture import replay,legal

def run():
    source=campaign.read(position.MATCH/'followup/6585.json');old=campaign.read(position.HERE/'BRANCHES.json')
    e,s,f=replay(edition,source['job'],source['full_prefix']);rows=[list(z[:10]) for z in audit.rows(f.state.vector)]
    assert len(source['full_prefix'])==367 and rows==old['physical'] and legal(f)==old['legal'] and len(legal(f))==15
    other=[('Reptomancer',6),('Reptomancer',7),('SlimeBoss',7),('GremlinLeader',7),('Darkling',3)]
    paths=[]
    for name,count in other:
        fake={'combat_state':{'monsters':[{'id':'Dagger'}]*(count-1)+[{'id':name}]}}
        assert not physical.many(fake) and compare.measured_fight(fake)==compare.parent.methods.actual_seven(fake)
        paths.append(dict(encounter=name,count=count))
    campaign.write(HERE/'SEVEN_REGRESSION.json',dict(seed=source['job']['seed'],signature=edition.interface_signature().state_sha256,
            prefix=367,all_original_rows_agree=True,all_public_actions=legal(f),old_source=campaign.sha(position.HERE/'BRANCHES.json'),older_encounters_delegated=paths))
if __name__=='__main__':run()
