from hashlib import sha256
from . import survey,edition,discard
from ..following_combat.capture import replay,step
from ...wall.verify import legal
from ...episode import state_bytes

def open_case(c):
    return replay(edition,c['job'],c['prefix'])
def inspect(i):
    c=survey.campaign.read(survey.HERE/'cases'/f'{i}.json')
    e,s,f=open_case(c)
    if not legal(f):return dict(index=i,reason='current_scope',gaps=f.action_gaps)
    n=len(discard.horn.cards(e)[0]);assert legal(f)==list(range(110,110+n)) and not f.action_gaps
    rows=[]
    for first in range(n):
        e,s,f=open_case(c);before=discard.horn.cards(e);clone=e._source._env.clone()
        picked=step(s,f,110+first)
        assert clone.is_valid(81+first) and clone.step(81+first) and tuple(clone.observe())==e._raw.raw_base
        assert legal(picked)==list(range(110,110+n-1))+[172,179] and not picked.action_gaps
        undo=step(s,picked,179);assert clone.step(81+first) and tuple(clone.observe())==e._raw.raw_base and legal(undo)==legal(f)
        again=110+e._raw.hand_order.remaining.index(first)
        picked=step(s,undo,again);assert clone.step(81+first) and tuple(clone.observe())==e._raw.raw_base
        replacement=(first+1)%n
        label=110+e._raw.hand_order.remaining.index(replacement)
        switched=step(s,picked,label);assert clone.step(81+first) and clone.step(81+replacement) and tuple(clone.observe())==e._raw.raw_base
        assert e._raw.hand_order.selected==(replacement,)
        chosen=before[0][replacement];out=step(s,switched,172)
        assert clone.step(145) and tuple(clone.observe())==e._raw.raw_base
        actual=discard.horn.cards(e)
        assert chosen not in actual[0] and chosen in actual[1],(i,replacement,chosen,actual[:2])
        assert legal(out) and not out.action_gaps,(i,replacement,out.action_gaps)
        rows.append(dict(first_slot=first,first_card=before[0][first],replacement_slot=replacement,
                         chosen_card=chosen,after_hand=actual[0],after_discard=actual[1],next_actions=legal(out),
                         physical_sha256=sha256(state_bytes(tuple(clone.observe()))).hexdigest()))
    print(i,n,flush=True);return dict(index=i,seed=c['job']['seed'],choices=rows)
if __name__=='__main__':
    groups=survey.campaign.read(survey.HERE/'GROUPS.json')
    rows=[]
    for i in next(g['indices'] for g in groups['groups'] if g['cause']=='pending_discard'):
        rows.append(inspect(i))
    survey.campaign.write(survey.HERE/'BRANCHES.json',dict(signature=edition.interface_signature().state_sha256,cases=rows))
