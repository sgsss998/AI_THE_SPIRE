"""Compare the fresh original prefix to the seeded retail retry across all recorded actions."""
from collections import Counter
from . import prefix,observer
from ...background_native.development_start import HERE as NATIVE
from ... import campaign

def run():
    folder=NATIVE/'development/random09'
    a,b=(prefix.journal(folder/name/'ACTIONS.jsonl') for name in ('recording','seven01'))
    assert len(a)==341 and len(b)>=341
    commands=[];outcomes=[];raw_changes=[];seen=set()
    forward,reverse={},{}
    for x,y in zip(a,b):
        if (x['aid'],x['command'])!=(y['aid'],y['command']):commands.append(x['index'])
        for phase in ('before','after'):
            sx,sy=x[phase],y[phase]
            key=sx['session'],sx['sequence']
            if key in seen:continue
            seen.add(key)
            gx,gy=(s['raw']['game_state'] for s in (sx,sy))
            issue=prefix.consistent(gx,gy,forward,reverse,'game')
            if issue:raw_changes.append(dict(index=x['index'],phase=phase,field=issue))
            def project(g):
                combat=g.get('combat_state') or {}
                return dict(floor=g['floor'],screen=g['screen_type'],health=[g['current_hp'],g['max_hp']],gold=g['gold'],
                    options=g.get('choice_list',[]),deck=[(c['id'],c['upgrades']) for c in g['deck']],
                    belt=[(p['id'],p['can_use'],p['can_discard']) for p in g['potions']],relics=[(r['id'],r['counter']) for r in g['relics']],
                    hand=[(c['id'],c['upgrades'],c['cost']) for c in combat.get('hand',[])],
                    live=[(i,m['id'],m['current_hp'],m['block'],m['intent'],m['move_adjusted_damage'],m['move_hits'],
                           sorted((p['id'],p['amount']) for p in m['powers']))
                          for i,m in enumerate(combat.get('monsters',[])) if m['current_hp']>0 and not m['is_gone']])
            left,right=project(gx),project(gy)
            diff=[k for k in left if left[k]!=right[k]]
            if diff:outcomes.append(dict(index=x['index'],phase=phase,fields=diff))
    result=dict(game=9,original_actions=len(a),seeded_replay_actions=len(b),overlap=len(a),
                frames=len(seen),different_commands=commands,core_differences=outcomes,raw_field_differences=raw_changes,
                first=campaign.sha(folder/'recording/ACTIONS.jsonl'),retry=campaign.sha(folder/'seven01/ACTIONS.jsonl'))
    campaign.write(observer.HERE/'RETAIL_REPEAT_9.json',result)
    print(len(seen),len(commands),len(outcomes),len(raw_changes),raw_changes[:1])
if __name__=='__main__':run()
