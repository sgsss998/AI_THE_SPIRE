"""Consume both physical potions in both orders, including when Discovery pauses the queue."""
from ..card_potions.verify import old
from .verify import at,resolve,statuses
from . import session
from ...campaign import write
from ...triage import rows
from ...wall.verify import step,legal
def main():
    records={r['seed']:r for _,r in rows(old.survey.RUNS/'discovery-300-v34')};examples=[]
    for seed,index in [(4520475250290958088,77),(4520475250290958088,78),(6351801222361683142,84),(6351801222361683142,85)]:
        r=records[seed]
        for reverse in (False,True):
            e,s,f=at(r,index);belt=list(map(int,f.state.vector[17:19]))
            assert f.policy_mask is not None
            targeted=next(i for i,w in enumerate(belt) if session.POT[w] in session.POTIONS);normal=1-targeted
            target=0;more=70+normal;throw=75+target*5+targeted
            sequence=[throw,more] if reverse else [more,throw];codes=[];initial=statuses(f)
            for a in sequence:
                assert a in legal(f);f=step(s,f,a);assert statuses(f)==initial
                codes.append(6*belt[targeted]+1+target if a==throw else 6*belt[normal])
                assert [v for v in f.state.vector[-150:-100] if v]==codes
            f,confirm=resolve(s,f)
            residual=[v for v in f.state.vector[-150:-100] if v]
            if session.POT[belt[normal]]=='SKILL_POTION':
                assert e._raw.choice_metadata['selection']['task_name']=='DISCOVERY'
                assert residual==([] if reverse else [6*belt[targeted]+1])
                if not reverse:assert statuses(f)==initial
                assert 177 in legal(f);f=step(s,f,177)
            else:assert residual==[]
            got=statuses(f)
            power='weak' if session.POT[belt[targeted]]=='WEAK_POTION' else 'vulnerable'
            assert got[target][power]==initial[target][power]+3
            examples.append(dict(seed=seed,index=index,belt=belt,sequence=sequence,queued=codes,confirm=confirm,
                discovery_remaining=residual,original_stats=initial,final_stats=got))
    write(session.HERE/'MIXED.json',dict(branches=examples));print(len(examples))
if __name__=='__main__':main()
