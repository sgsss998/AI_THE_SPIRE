"""Rebuild each development fight from its two recorded seeds, then check all distinct physical upgrades."""
from hashlib import sha256
from . import classify as data, edition, smith
from ... import episode
from ...death_family.verify import step
from ...shop_range.followup.effects import reader
from ...wall.verify import legal

CASES=(604,1053,1263)


def record_decks():
    decks=[]
    for i in CASES:
        case=data.campaign.read(data.HERE/f'case-{i}.json')
        engine,_,frame=data.replay(data.baseline,case['job'],case['actions'])
        deck=smith.old.current_deck(engine)
        assert not legal(frame) and frame.page=='GRID_UNVERIFIED'
        names=engine._source._backend.CARD_IDS
        decks.append(dict(index=i,seed=case['job']['seed'],floor=frame.state.vector[3],public_bottle_refs=frame.state.vector[3114:3118],
                          old_internal_bottle_refs=engine._current.state.vector[3114:3118],permanent=[
                              dict(native=names[c-1],wire=c,level=n,misc=x,bottled=bool(b)) for c,n,x,b in deck],
                          physical_choices=case['after']['slots']))
    data.campaign.write(data.HERE/'DECKS.json',decks)


def branch(case,slot,physical):
    e,s,f=data.replay(edition,case['job'],case['actions'])
    env=e._source._env
    grid=case['after']['slots'];refs=f.state.vector[3114:3118]
    original=smith.old.current_deck(e);old_rng=reader().streams(env)
    choices=[110+i for i in range(len(grid))]
    assert legal(f)==choices+[173] and f.page=='PERMANENT_CARD_GRID' and f.policy_mask==f.supported_actions
    assert tuple(f.state.vector[2684:2684+len(grid)])==tuple(203+int(r[2]) for r in grid)
    if slot==0:
        f=step(s,f,173)
        assert f.page=='DELEGATED' and f.state.vector[6]==7 and f.supported_actions[111]
        assert smith.old.current_deck(e)==original and reader().streams(e._source._env)==old_rng
        f=step(s,f,111)
        assert f.page=='PERMANENT_CARD_GRID' and legal(f)==choices+[173]
        env=e._source._env
    clone=env.clone()
    assert clone.is_valid(81+slot) and clone.step(81+slot)
    f=step(s,f,choices[slot]);assert legal(f)==[172,173] and f.state.vector[3114:3118]==refs
    assert smith.old.current_deck(e)==original and f.state.vector[325+6*slot]==1
    if slot==0:
        f=step(s,f,173);assert legal(f)==choices+[173] and smith.old.current_deck(e)==original
        f=step(s,f,choices[slot])
    f=step(s,f,172);actual=smith.old.current_deck(e)
    assert tuple(clone.observe())==e._raw.raw_base
    expected=list(original);c,up,m,b=expected[physical];expected[physical]=(c,up+1,m,b)
    assert actual==tuple(expected) and reader().streams(env)==old_rng
    assert f.page=='PERMANENT_CARD_LEAVE' and legal(f)==[171] and f.state.vector[3114:3118]==refs
    f=step(s,f,171)
    assert legal(f) and f.state.vector[6]==5 and f.state.vector[3114:3118]==refs
    return dict(public_action=choices[slot],physical_position=physical,card=checked_name(e,c),bottled=bool(b),refs=refs,
                clone_state_sha256=sha256(episode.state_bytes(tuple(clone.observe()))).hexdigest())


def checked_name(engine,wire):return engine._source._backend.CARD_IDS[wire-1]


def run():
    output=[]
    for i in CASES:
        case=data.campaign.read(data.HERE/f'case-{i}.json')
        rows=[branch(case,j,r[2]) for j,r in enumerate(case['after']['slots'])]
        output.append(dict(index=i,seed=case['job']['seed'],branches=rows));print(i,len(rows),flush=True)
    data.campaign.write(data.HERE/'BRANCHES.json',dict(candidate=edition.interface_signature().state_sha256,rows=output))


if __name__=='__main__':
    import sys
    record_decks() if 'decks' in sys.argv else run()
