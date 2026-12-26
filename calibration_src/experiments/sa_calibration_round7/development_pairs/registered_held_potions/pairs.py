"""Compare original UUID receipts, pending actions, costs and RNG to the corrected public interface."""
from collections import Counter
from pathlib import Path
import gzip,json,sys
from . import source

def records(file):
    with gzip.open(file,'rt') as stream:return [json.loads(line) for line in stream]

def named(cards):return [(c['id'],c['upgrades'],c['cost']) for c in cards]

def model(cards):return [(c[0],c[3],c[5]) for c in cards]

def ids(cards):return [c['uuid'] for c in cards]

def validate(i,folder):
    p=source.HERE;read=source.campaign.read;dest=p/folder;report=read(dest/'RESULT.json');fix=read(p/f'FIXED_{i}.json');n=fix['n']
    rows=records(dest/'ACTIONS.jsonl.gz');ticks=records(dest/'QUEUE.jsonl.gz');al=read(dest/'ALIGNMENT.json')
    assert all(source.campaign.sha(dest/k)==v for k,v in report['files'].items()) and len(rows)==report['inputs']
    assert all(a['packet']==r['before']['raw_hash'] and a['command']==r['command'] for a,r in zip(al,rows,strict=True))
    by_step={a['model_before']+1: rows[a['native_index']-1] for a in al if a['kind']=='registered'}
    pot=by_step[n];assert pot['command']=='potion use 0'
    def game(row):return row['raw']['game_state']
    def pick(v):return v['screen_state'].get('selected',[])
    def physical(v):return list(v['combat_state']['hand'])+pick(v)
    def rng(t):return list(map(int,t['card_rng']))
    initial=game(pot['before']);old=initial['potions'][0];assert old['can_use'] and old['can_discard'] and not old['requires_target']
    evidence=[];raw_cost_differences=[]
    fixed=fix['steps']
    def check_fields(g,s):
        assert (g['current_hp'],g['max_hp'],g['gold'],g['floor'])==tuple(s['snapshot'][k] for k in ('hp','max_hp','gold','floor'))
        assert Counter(named(physical(g)))==Counter(model(s['hand']))
        for key in ('draw','discard'):
            right=model(s[key]);left=named(g['combat_state'][key+'_pile'])
            assert [(a,u) for a,u,_ in left]==[(a,u) for a,u,_ in right]
            for j,((card,up,java_cost),(_,_,engine_cost)) in enumerate(zip(left,right,strict=True)):
                if java_cost==engine_cost:continue
                assert (card,java_cost,engine_cost)==('Regret',-2,-3) and key=='draw'
                raw_cost_differences.append(dict(step=n+len(evidence),pile=key,slot=j,card=card,model=engine_cost,original=java_cost))
    for j,s in enumerate(fixed):
        row=by_step[n+j];g=game(row['before']);check_fields(g,s)
        assert s['menu']==sorted(row['legal']) and row['aid']==s['next'] and not s['issues']
        evidence.append(dict(step=n+j,native=row['index'],aid=row['aid'],screen=g['screen_type'],legal=s['menu'],
            selected=ids(pick(g)),hand=ids(g['combat_state']['hand']),rng=s['rng'],pending=[q for q in s['pending'] if q]))
    name,amount=('DiscoveryAction',1) if i==4985 else ('DrawCardAction',3)
    pending=[(j,s) for j,s in enumerate(ticks) if s['screen']=='HAND_SELECT' and [name,amount] in s['pending'] and s['current']==['DiscardAction',1]]
    assert pending and all(s['belt'][0]=='Potion Slot' for _,s in pending)
    off=pending[0][0];before=ticks[off-1];held=pending[0][1]
    assert before['screen']=='HAND_SELECT' and before['belt'][0]==old['id'] and [name,amount] not in before['pending']
    assert before['pending']==[['UseCardAction',1]] and held['pending']==[['UseCardAction',1],[name,amount]]
    assert all(before[k]==held[k] for k in ('draw','hand','selected','discard','card_rng')) and rng(before)==fixed[0]['rng']
    assert all(rng(frame)==fixed[1]['rng'] and frame['draw']==before['draw'] and frame['discard']==before['discard'] for _,frame in pending)
    row=by_step[n+2];chosen=pick(game(row['before']));assert row['command']=='key CONFIRM' and len(chosen)==1
    settled=game(row['after']);assert chosen[0]['uuid'] in ids(settled['combat_state']['discard_pile'])
    if i==4985:
        cards=settled['screen_state']['cards'];assert settled['screen_type']=='CARD_REWARD'
        assert [c['id'] for c in cards]==[c[2] for c in fixed[3]['shown'] if c[2] is not None]==['Blade Dance','Dodge and Roll','Reflex']
        chosen_result=game(by_step[n+3]['after']);found=[c for c in chosen_result['combat_state']['hand'] if c['id']=='Reflex']
        assert len(found)==1 and found[0]['cost']==-2 and not found[0]['is_playable'] and found[0]['uuid'] not in ids(physical(initial))
        offer=next(s for s in ticks[off:] if s['screen']=='CARD_REWARD');assert rng(offer)==fixed[3]['rng']
        assert any(rng(s)==fixed[4]['rng'] and any(c[0]==found[0]['uuid'] for c in s['hand']) for s in ticks[off:])
        result=dict(cards=named(cards),third=found[0]['uuid'],actual_cost=found[0]['cost'],turn_cost_model=fixed[4]['hand'][-1][-1],can_skip=177 in fixed[3]['menu'])
    else:
        cards=settled['combat_state']['hand'][-3:];expected=list(reversed(initial['combat_state']['draw_pile'][-3:]))
        assert ids(cards)==ids(expected) and named(cards)==model(fixed[3]['hand'][-3:])
        assert len(set(ids(cards)))==3 and ids(game(by_step[n+1]['before'])['screen_state']['selected'])!=ids(chosen)
        assert rng(before)==fixed[3]['rng']
        result=dict(cards=named(cards),drawn_uuids=ids(cards),top_three_uuids=ids(expected),selected_before=ids(pick(initial)),discarded=ids(chosen))
    return dict(index=i,native_run=folder,signature=fix['signature'],plan_signature=read(dest/'PLAN.json')['signature'],original=report['source'],
            seed=report['seed'],steps=report['model_steps'],real_inputs=report['inputs'],extras=report['extra'],status=report['status'],
            floor=report['floor'],hp=report['hp'],queue_before=before['pending'],queue_after=held['pending'],native_pending_ticks=[j for j,_ in pending],
            logical_pending_frame_count=len(pending),initial_rng=rng(before),selected_discard_uuid=chosen[0]['uuid'],direct_decisions=evidence,raw_cost_differences=raw_cost_differences,result=result)

def run(i,folder):
    data=validate(i,folder);source.campaign.write(source.HERE/f'PAIR_{folder}.json',data)
    print(i,folder,data['real_inputs'],data['result'],flush=True)
if __name__=='__main__':
    for folder in sys.argv[1:]:run(int(folder.split('_')[-1]),folder)
