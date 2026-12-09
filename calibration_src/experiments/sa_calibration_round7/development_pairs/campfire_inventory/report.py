"""Link each original campfire frame to a replay and report downstream failures separately."""
from collections import Counter
from .original import HERE,CASES
from ... import campaign
def run():
    routes=campaign.read(HERE/'ROUTES.json')
    assert routes['completed']==len(routes['registered'])==29
    rows=[];reasons=Counter();types=set()
    for index in routes['registered']:
        raw=HERE/f'RETAIL_{index}_discard.json'
        r=campaign.read(raw)
        pair=campaign.read(HERE/'pairs'/f'{index}.json')
        route=campaign.read(HERE/'routes'/f'{index}.json');game=route['episode']
        assert r['case']==campaign.sha(CASES/'cases'/f'{index}.json')
        assert pair['signature']==route['signature']==routes['signature'] and route['original_receipt']==pair['original']==campaign.sha(raw)
        assert len(pair['phases'])==len(r['rows']) and len(pair['inputs'])==len(r['script']) and game['determinism']['matched']
        assert set(r['rows'][0]['shown'])==set() and all(not p[1] for p in r['rows'][0]['belt'])
        types.update(p[0] for p in r['rows'][0]['belt'] if p[0]!='Potion Slot')
        reasons[game['reason']]+=1
        rows.append(dict(index=index,frames=len(r['rows']),commands=len(r['script']),positions=len(r['rows'][1]['shown']),
            available_potions=[p[0] for p in r['rows'][0]['belt']],upgraded=pair['physical_position'],
            old_prefix=route['old_prefix'],identical_prefix=route['same_prefix'],end=game['reason'],floor=game['engine_floor'],
            clean=game['reason'] in campaign.TERMINAL and not game['first_issue'],first_issue=game['first_issue']))
    old=campaign.read(HERE/'FRUIT_BACK_BASELINE.json')
    new=campaign.read(HERE/'FRUIT_BACK_INTEGRATED.json')
    assert old['error'] and new['error'] is None and len(new['rows'])==9 and all(r['complete'] for r in new['rows'])
    summary=dict(signature=routes['signature'],registered=29,original_frames=sum(r['frames'] for r in rows),
      original_commands=sum(r['commands'] for r in rows),shown_positions=sum(r['positions'] for r in rows),
      potion_types=sorted(types),endpoints=reasons,natural_clean=sum(r['clean'] for r in rows),cases=rows,
      fruit_return_signature=new['signature'],fruit_native=campaign.sha(HERE/'RETAIL_886_fruitback.json'))
    campaign.write(HERE/'RESULT.json',summary)
    print({k:v for k,v in summary.items() if k not in ('potion_types','cases')})
if __name__=='__main__':run()
