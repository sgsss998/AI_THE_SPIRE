from .position import MATCH,campaign,HERE
from . import edition,audit
from ..following_combat.capture import replay,step,legal
from ...ordinary_pairs.horn import cards
from ...deep_events.v70_encounters.verify import fork_each
from ...double_split.coordinates import decode,encode
def run():
    r=campaign.read(MATCH/'followup/6585.json');aa=r['full_prefix']
    e,s,p=replay(edition,r['job'],aa[:-1]);f=step(s,p,aa[-1]);v=f.state.vector
    print(f.page,f.action_gaps,legal(f),'counts',v[1770],'audit',edition.checks.audit_frame(f),edition.checks.audit_transition(p,170,f),flush=True)
    ids=e._source._backend.CARD_IDS;print('hand',[(ids[c[0]-1],c[2]) for c in cards(e)[0]],flush=True)
    print('slots',[(x[0],x[1],x[2],x[6]) for x in audit.rows(v)],flush=True)
    print('controls',[(a,decode(a)) for a in legal(f)],flush=True)
if __name__=='__main__':run()
