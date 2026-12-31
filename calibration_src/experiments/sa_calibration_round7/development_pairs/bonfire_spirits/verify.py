from hashlib import sha256
from . import edition,sources,session
from ... import episode
from ...wall.verify import legal
from ...shop_range.followup.effects import reader

def branch(case,j):
    e,s,f=sources.replay(edition,case['job'],case['actions']);assert f.page==session.shrine.INTRO
    for page in (session.shrine.ACCEPT,'PERMANENT_CARD_GRID'):
        assert legal(f)==[110] and f.policy_mask==f.supported_actions
        f=sources.step(s,f,110);assert f.page==page
    slots=case['slots'];pos=slots[j];action=session.choice_action(j)
    assert legal(f)==[session.choice_action(i) for i in range(len(slots))] and f.policy_mask==f.supported_actions
    assert list(f.state.vector[2684:2684+len(slots)])==[203+i for i in slots]
    env=e._source._env;old=session.current_deck(e);rng=reader().streams(env)
    clone=env.clone();assert clone.is_valid(81+j) and clone.step(81+j)
    f=sources.step(s,f,action)
    assert f.page=='PERMANENT_CARD_PREVIEW' and legal(f)==[172,173] and session.current_deck(e)==old and reader().streams(env)==rng
    f=sources.step(s,f,173);assert f.page=='PERMANENT_CARD_GRID' and session.current_deck(e)==old and f.policy_mask==f.supported_actions
    f=sources.step(s,f,action);f=sources.step(s,f,172)
    assert f.page=='PERMANENT_CARD_LEAVE' and legal(f)==[110] and not f.action_gaps
    actual=session.current_deck(e);assert actual==old[:pos]+old[pos+1:]
    raw=tuple(clone.observe());assert raw==e._raw.raw_base and reader().streams(env)==rng
    name=case['cards'][pos]['native']
    before=list(case['resources']);after=f.state.vector[:3];tier=session.shrine.TIERS[name]
    if tier=='rare':before[1]+=10
    if tier in ('rare','uncommon'):before[0]=before[1]
    if tier in ('common','special'):before[0]=min(before[1],before[0]+5)
    assert tuple(before)==after
    old_held=list(case['relics']);new_held=list(f.state.vector[32:112]);wanted=old_held.copy()
    if tier=='curse':
        target=next(i for i in range(0,80,2) if not old_held[i]);wanted[target]=session.shrine.POOP
    assert new_held==wanted
    irefs=[int(x)-(int(x)>pos+1) if x else 0 for x in case['bottle_refs'][1:]]
    assert list(f.state.vector[3115:3118])==irefs
    f=sources.step(s,f,110);assert legal(f) and f.state.vector[6]==5 and list(f.state.vector[3115:3118])==irefs
    return dict(action=action,offered_slot=j,deck_position=pos,card=name,tier=tier,after=after,bottles=irefs,
                physical_sha256=sha256(episode.state_bytes(raw)).hexdigest(),spirit_poop_gained=tier=='curse')

def run():
    result=[]
    for case in sources.campaign.read(sources.HERE/'DECKS.json'):
        branches=[branch(case,j) for j in range(len(case['slots']))]
        result.append(dict(index=case['index'],seed=case['seed'],branches=branches))
        print(case['index'],len(branches),flush=True)
    sources.campaign.write(sources.HERE/'BRANCHES.json',dict(signature=edition.interface_signature().state_sha256,rows=result))
if __name__=='__main__':run()
