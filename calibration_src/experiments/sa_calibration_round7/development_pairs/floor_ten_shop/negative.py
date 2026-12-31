"""Prove the masked old command, then reject wrong receipts and a false original menu."""
from copy import deepcopy
from . import source,session,edition,paired
from ..following_combat.capture import legal

def run():
    job,old=source.inputs()
    old_e,_,before=source.at(source.parent)
    e,s,f=source.at(edition)
    assert set(legal(before))|{118}==set(legal(f)) and 118 not in legal(before)
    assert before.state.vector==f.state.vector and before.action_gaps and not f.action_gaps
    record=source.campaign.read(source.HERE/'ORIGINAL_shard_card.json')
    expected=paired.retail(record['rows'][1]);source_model=paired.model(e,f)
    assert source_model==expected
    v=e._inner._parent.state.vector
    p=old_e._source._env.clone();aid=81+9
    assert p.is_valid(aid) and p.step(aid)
    w=tuple(p.observe())
    assert session.ordinary(v,w,9)
    wrong=[]
    def change(i,delta,label):
        x=list(w);x[i]+=delta;assert not session.ordinary(v,tuple(x),9);wrong.append(label)
    change(2,1,'wrong price paid')
    change(0,-1,'unexpected HP loss')
    change(17,1,'spurious potion in an empty slot')
    change(32+2*int(v[23]),-1,'wrong new relic')
    change(322+6*9+3,1,'sold shard is still priced')
    new=source.step(s,f,118)
    assert (new.state.vector[2],new.state.vector[2772])==(45,0) and not session.pay.bank(e._source._env)
    assert all(not new.supported_actions[a] for a in (70,71,105,106))
    checks={'old_missing_buy_id':118,'only_new_button':118,'initial_bank':bool(f.state.vector[2772]),'spent_bank':bool(new.state.vector[2772]),
            'false_physical_receipts_rejected':wrong,'source_original_shelf':record['rows'][1]['choices']}
    source.campaign.write(source.HERE/'NEGATIVE.json',checks)
if __name__=='__main__':run()
