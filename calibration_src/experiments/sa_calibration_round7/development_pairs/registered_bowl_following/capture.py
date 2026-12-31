"""Recover the first subsequent reward menu on each of the two new Looter continuations."""
import json,gzip
from pathlib import Path
from ..registered_looter_bowl import edition,capture as parent
from ..following_combat.capture import replay,step
from ..reward_recheck.survey import observe
from ...development_rewards.encounters.session import enemy_receipt
from ... import campaign
HERE=Path(__file__).resolve().parent
def run(i):
    file=parent.HERE/f'ROUTE_{i}.json.gz'
    row=json.loads(gzip.decompress(file.read_bytes()))
    job=campaign.read(parent.HERE/f'INPUT_{i}.json')['job']
    j=row['first_partial']['step'];prefix=row['actions'][:j];e,s,f=replay(edition,job,prefix[:-1])
    before=observe(e,f);rng=parent.rng(e)
    f=step(s,f,prefix[-1]);after=observe(e,f);raw=e._raw
    packet=dict(index=i,job=job,source=campaign.sha(file),signature=edition.interface_signature().state_sha256,step=j,
                inputs=prefix,before=before,after=after,pre_rng=rng,end_rng=parent.rng(e),actors=enemy_receipt(e._source._env,f.engine_steps),
                raw_packet=raw.packet_sha256,public=f.page,public_gaps=f.action_gaps,
                physical=[(z['kind_name'],z['parameters'],z['legal']) for z in raw.choice_metadata['choices']],
                held=e._inner.delegate._reward.__class__.__name__)
    campaign.write(HERE/f'CASE_{i}.json',packet)
    print(i,j,f.page,f.action_gaps,after['relics'],after['belt'],packet['held'],[m['id'] for m in packet['actors']],packet['physical'],flush=True)
if __name__=='__main__':
    for i in (1096,2499):run(i)
