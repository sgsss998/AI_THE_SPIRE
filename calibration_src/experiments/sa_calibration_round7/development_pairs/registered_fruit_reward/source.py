import gzip,json
from pathlib import Path
from ..registered_wheel_removal import edition,source as parent
from ..following_combat.capture import replay,step,legal
from ..registered_looter_bowl import capture as assets

HERE=Path(__file__).resolve().parent
io=parent.campaign

def relic_class(k):
    return 'Boot' if assets.REL[k]=='THE_BOOT' else assets.relic_class(assets.REL[k])


def run():
    arc=parent.HERE/'ROUTE.json.gz';route=json.load(gzip.open(arc,'rt'));job,_=parent.inputs();j=357;actions=route['actions']
    old=io.read(parent.HERE/'REMAINING_REWARD.json');assert old['source']==io.sha(arc) and len(actions)==507
    e,s,f=replay(edition,job,actions[:j-1])
    def snap():
        raw=e._raw;v=raw.raw_base;owner=e._inner.delegate._reward;names=e._source._backend.CARD_IDS
        return dict(page=f.page,legal=legal(f),gap=f.action_gaps,scene=v[3:10],stats=v[:26],held=[[relic_class(k),n] for k,n in assets.relics(v)],
            deck=[[names[k-1],u] for k,u in assets.deck(v)],belt=[assets.POTIONS.get(x) for x in v[17:17+int(v[16])]],keys=v[12:15],
            owner=type(owner).__module__+'.'+type(owner).__name__,holder_fields=list(vars(owner)),rows=getattr(owner,'rows',None),memory=list(getattr(owner,'memory',[])),
            actions=getattr(owner,'_actions',None),public_owner_masks=getattr(owner.frame().policy,'unknown_actions',None),
            wire=raw.packet_sha256,bindings=[(b.policy_id,b.simulator_id) for b in raw.bindings],physical=[i for i,x in enumerate(raw.backend_mask) if x],
            streams=assets.rng(e))
    before=snap();f=step(s,f,actions[j-1]);after=snap()
    packet=dict(job=job,parent=edition.interface_signature().state_sha256,archive=io.sha(arc),prior=io.sha(parent.HERE/'REMAINING_REWARD.json'),
        prefix=actions[:j],old_continuation=actions[j:],before=before,after=after)
    io.write(HERE/'CASE.json',packet);print(after['owner'],after['holder_fields'],after['actions'],after['bindings'],after['rows'],flush=True)


if __name__=='__main__':run()
