"""Compare the same frozen game input sequences in the signed pre-blast build."""
from ... import returned_shop_and_jaw_thorns as baseline,campaign
from ..following_combat.capture import replay
from ...wall.verify import legal
from . import cohort,edition
def main():
    groups=campaign.read(cohort.HERE/'GROUPS.json')['groups']
    chosen=groups['corpse_explosion']
    controls={name:groups[name][0] for name in ('new_block_on_lethal_hit','existing_block_choked_louse','angry_gremlin','fungal_spores')}
    def check(c,version):
        i=c['index'];r=campaign.read(cohort.HERE/'cases'/f'{i}.json')
        e,s,f=replay(version,r['job'],r['prefix'])
        actors=cohort.survey.state(e,f)['rows']['rows']
        return dict(index=i,seed=c['seed'],same_physical=actors==r['last_after']['rows']['rows'],legal=legal(f),gaps=list(f.action_gaps))
    affected=[check(c,baseline) for c in chosen]
    assert all(r['same_physical'] and not r['legal'] for r in affected)
    controls={name:(check(c,baseline),check(c,edition)) for name,c in controls.items()}
    assert all(old==new for old,new in controls.values())
    campaign.write(cohort.HERE/'OVERLAP.json',dict(baseline=baseline.interface_signature().state_sha256,version=edition.interface_signature().state_sha256,cases=affected,other_mechanisms=controls))
    print(len(affected),len(controls))
if __name__=='__main__':main()
