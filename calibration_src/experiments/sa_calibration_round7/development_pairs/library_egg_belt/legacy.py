"""Ensure all legacy empty-belt Library positions still select the same physical last card."""
from ...bonfire_colorless.library import sample,session as prior,candidate as old
from . import source,candidate

def run():
    out=[];mod=candidate.wrap(old)
    for r in sample.examples():
        def branch(runtime):
            e,s,f=sample.to(r,runtime);f=source.step(s,f,110);names=e._source._backend.CARD_IDS
            assert f.page==prior.PAGE and source.legal(f)==list(range(110,130))
            pre=tuple(f.state.vector);a=source.step(s,f,129);b=source.step(s,a,110)
            return dict(offers=[names[int(pre[323+6*j])-1] for j in range(20)],actions=source.legal(f),before=pre[:5],after=b.state.vector[:5],
                leave=a.page,next=b.page,added=names[source.deck(b.state.vector)[-1][0]-1])
        parent=branch(old);extended=branch(mod)
        assert parent==extended and parent['added']==parent['offers'][-1]
        out.append(dict(seed=r['seed'],**parent));print(r['seed'],parent['added'],flush=True)
    assert len(out)==3;source.campaign.write(source.HERE/'LEGACY.json',dict(edition=mod.interface_signature().state_sha256,records=out))
if __name__=='__main__':run()
