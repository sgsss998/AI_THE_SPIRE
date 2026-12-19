from copy import deepcopy
from pathlib import Path
from experiments.sa_calibration_round6.reference import read,write,sha
from ... import timed_payment as edition
from ...wall.verify import step
from ...background_native.adjudicate import rows
from .. import session as shop
from . import adapter
HERE=Path(__file__).parent
SOURCE=HERE.parents[1]/'background_native/development/random04'

def run():
    inputs=rows(SOURCE/'recording/ACTIONS.jsonl')
    report=read(SOURCE/'replays/timed-v60/COMPARISON.json')
    def state(n):
        e=edition.make_engine();s=edition.make_session(e);f=s.reset(report['seed'])
        for r in report['rows'][:n-1]:
            if r['status']=='executed': f=step(s,f,r['public_action'])
            for _,extra in r.get('incidental_actions',[]): f=step(s,f,extra)
        return e,s,f
    receipts=[]
    for n in (44,45):
        row=inputs[n-1]
        native=row['before']['raw']['game_state']
        for ordinal,k in enumerate(i for i,l in enumerate(native['choice_list']) if l=='skill potion'):
            e,s,f=state(n)
            a,proof=adapter.bind(dict(row,aid=110+k),f,e)
            assert proof['original_store_slot']==ordinal and proof['simulator_store_slot']==10+ordinal
            assert a in [i for i,b in enumerate(f.supported_actions) if b]
            before=e._source._current.raw_base
            bought=step(s,f,a);after=e._source._current.raw_base
            old,new=map(shop.stock.stock,(before,after))
            assert new[10+ordinal]==(0,)*5 and new[11-ordinal]==old[11-ordinal]
            assert after[2]==before[2]-55 and after[17]==old[10+ordinal][1]
            receipts.append(dict(index=n,command='choose '+str(k),action=a,gold_before=before[2],gold_after=after[2],
                                 belt_after=after[17:19],potion_shelf_after=new[10:13],native_hash=row['before']['raw_hash'],binding=proof))
        for problem in ('incorrect_id','wrong_price','wrong_gold','missing_original_bottle','incorrect_choice','changed_public_face','false_affordability'):
            e,s,f=state(n);b=deepcopy(row);g=b['before']['raw']['game_state'];ss=g['screen_state'];j=g['choice_list'].index('skill potion')
            if problem=='incorrect_id': ss['potions'][0]['id']='Strength Potion'
            elif problem=='wrong_price': ss['potions'][1]['price']+=1
            elif problem=='wrong_gold': g['gold']-=1
            elif problem=='missing_original_bottle': ss['potions'].pop()
            elif problem=='incorrect_choice': g['choice_list'][0]='invalid'
            else:
                from dataclasses import replace
                v=list(f.state.vector);i=322+j*6+(1 if problem=='changed_public_face' else 5);v[i]+=1
                f=replace(f,state=replace(f.state,vector=tuple(v)))
            bound=adapter.bind(dict(b,aid=110+j),f,e);assert bound is None or bound[0] is None,(n,problem,bound)
    write(HERE/'BRANCHES.json',dict(source=sha(SOURCE/'recording/ACTIONS.jsonl'),natural_actions=[inputs[43]['command'],inputs[44]['command']],
                                    alternative_model_purchases=receipts,negative_cases_per_state=7))
if __name__=='__main__': run()
