"""Seed only the original loot sources before the final real end-turn branch."""
from . import source
from ..registered_looter_bowl.capture import rng
def run():
    job,actions=source.inputs();e,s,f=source.replay(source.edition,job,actions[:-1]);before=rng(e)
    source.step(s,f,170);assert rng(e)==before
    source.campaign.write(source.HERE/'LOOT_WORDS.json',dict(seed=job['seed'],act=int(f.state.vector[4]),words=before,route=source.campaign.sha(source.previous.HERE/'ROUTE.json.gz')))
if __name__=='__main__':run()
