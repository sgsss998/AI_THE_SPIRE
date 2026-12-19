"""Try incorrect physical claims before binding the reward actions."""
import copy
from experiments.reward_ui_adapter.adapter import Unsupported
from . import candidate,session,source

def run():
    result=[]
    for idx in (2975,8670,9963):
        case=source.files.read(source.HERE/f'SOURCE_{idx}.json')
        engine,_,f=source.replay(candidate,case['job'],case['prefix'])
        owner=engine._inner.delegate._reward;assert isinstance(owner,session.Reward)
        for kind,amount in [('gold',1),('card_identity',1),('upgraded',1),('mushroom',1)]:
            rows=[list(r) for r in owner.rows]
            if kind=='gold':rows[0][1]+=amount
            elif kind=='card_identity':rows[1][1]=rows[2][1]
            elif kind=='upgraded':rows[1][2]=1-rows[1][2]
            else:rows[4][1]+=amount
            try:session.check_claims(owner.provider,rows)
            except Unsupported:result.append(dict(index=idx,corruption=kind,rejected=True))
            else:raise ValueError((idx,kind,'accepted'))
        assert owner.provider.peek()==owner.p and f.page=='COMBAT_REWARD'
    source.files.write(source.HERE/'NEGATIVE.json',dict(signature=candidate.interface_signature().state_sha256,results=result))
    print(len(result),'corruptions rejected')

if __name__=='__main__':run()
