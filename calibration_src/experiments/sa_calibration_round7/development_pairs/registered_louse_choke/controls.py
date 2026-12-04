"""A nonlethal fixed-HP contrast, a missing Choke, and swapped remainder of the shuffle stream."""
from tempfile import TemporaryDirectory
from . import source,session,edition,original
def run():
    e,s,f=source.before(3311,edition)
    env=e._source._env;copy=env.clone()
    with TemporaryDirectory() as tmp:control=session.previous.build(tmp,source.HERE/'control.cpp','_choke_four_hp')
    control.raise_hp(env,copy);before=copy.clone()
    a=source.register()[3311][1]['actions'][-1];b=next(b.simulator_id for b in e._raw.bindings if b.policy_id==a)
    assert copy.step(b);assert not session.choke(before,copy,b,1,3)
    st=session.ROWS(tuple(copy.observe()))[1]
    assert (st[1],st[3],st[session.CHOKED])==(1,6,3)
    z=source.campaign.read(source.HERE/'RETAIL_3311_control.json')['rows']
    assert (st[1],st[3])==(z[1]['actors'][1]['hp'],z[1]['actors'][1]['block'])
    f=source.step(s,f,a);a=original.FOLLOW[3311];move=next(b.simulator_id for b in e._raw.bindings if b.policy_id==a)
    prior=copy.clone();assert copy.step(move);assert session.choke(prior,copy,move,1,3)
    r=session.ROWS(tuple(copy.observe()))[1]
    assert not session.editor().settle_choke(copy,1,int(r[0]),int(r[2])+1,3,int(r[3]))
    assert session.editor().settle_choke(copy,1,int(r[0]),int(r[2]),3,int(r[3]))
    assert not session.editor().settle_choke(copy,1,int(r[0]),int(r[2]),3,int(r[3]))
    real=z[-1]['actors'];rows=session.ROWS(tuple(copy.observe()))
    for j,n in enumerate(real):assert (rows[j][1],rows[j][3])==(n['hp'],n['block'])
    e,s,f=source.before(4741,edition);a=source.register()[4741][1]['actions'][-1]
    prior=f.state.vector;before_cards=session.horn.cards(e);rng1=session.horn_shuffle.stream(e._source._env)
    f=source.step(s,f,a);last=f.state.vector;end_cards=session.horn.cards(e);rng2=session.horn_shuffle.stream(e._source._env)
    def test(words,post):return session.horn_gain(prior,last,a%10,(a-10)//10,before_cards,post,words,rng2)
    assert test(rng1,end_cards)
    assert not test((rng1[1],rng1[0],rng1[2]),end_cards)
    fake=(end_cards[0][::-1],*end_cards[1:]);assert not test(rng1,fake)
    source.campaign.write(source.HERE/'CONTROLS.json',dict(nonlethal_original=source.campaign.sha(source.HERE/'RETAIL_3311_control.json'),
        nonlethal_after=[1,6,3],death_after=[int(rows[1][1]),int(rows[1][3])],wrong_owner_denied=True,duplicate_denied=True,
        bad_shuffle_denied=True,wrong_card_order_denied=True,registered_shuffle=list(rng1),drawn_physical_card=list(end_cards[0][-1])))
if __name__=='__main__':run()
