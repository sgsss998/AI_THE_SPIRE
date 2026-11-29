"""Verify both branches use the same retail binary, source seed and public interface, then seal the evidence."""
from collections import Counter
import gzip
import json
from .plan import HERE,PRIOR,edition,source


def run():
    c=source.campaign;sig=edition.interface_signature().state_sha256
    base=c.read(PRIOR/'bound_grid/ELITE_NATURAL.json');real=c.read(HERE/'ELITE_NATURAL.json')
    plan=c.read(HERE/'PLAN.json');survival=c.read(HERE/'SURVIVAL.json');hand=c.read(HERE/'HAND.json')
    assert {plan['signature'],survival['signature'],hand['signature']}=={sig}
    assert (base['seed'],base['source'])==(real['seed'],real['source'])
    assert real['original_launch']!=base['original_launch'] and real['matched_actions']==321
    assert real['terminal_screen']=='GAME_OVER' and real['complete_registered_route'] and not real['won']
    assert real['simulation_prefix']==c.sha(HERE/'PLAN.json') and plan['source_plan']==base['simulation_prefix']
    for n,digest in real['files'].items():assert c.sha(HERE/n)==digest
    menus=survival['split_living_decisions'];assert len(menus)==4 and len(hand['states'])==2
    for row in menus:
        assert row['forecast_original']==row['forecast_model']
        a,b=row['direct_telegraph_by_physical_slot']
        assert a==b==row['forecast_model']
        assert all(p['status_equal'] for p in row['verified_physical_rows'])
    assert [sum(n*k for n,k in r['forecast_original']) for r in menus]==[22,22,18,18]
    assert [a['slot'] for a in survival['original_targets_hit']]==[0,2,4]
    total=sum(len(d['menu']) for d in menus+hand['states']);assert total==37
    branches=sum(len(d['public_target_bindings']) for d in menus);assert branches==15
    f=c.read(HERE/'ELITE_FIELDS.json');diff=Counter(k for d in f['differences'] for k in d['fields'])
    binding=all(set(d['fields'])=={'relics'} for d in f['differences'] if 315<=d['after_actions']<=320)
    assert binding and sum(diff.values())==286 and diff['relics']==281 and f['group_checks']==5736
    for d in f['differences']:
        h=d['fields']['relics']
        a=dict(h['original']);b=dict(h['model']);assert a.pop('neowslament')==-2 and b.pop('neowslament')==-1 and a==b
    j=[json.loads(x) for x in gzip.open(HERE/'ELITE_NATURAL_ACTIONS.jsonl.gz','rt')]
    assert j[-1]['after']==real['terminal']
    summary=dict(edition=sig,seed=real['seed'],real_inputs=len(j),states=f['states'],audited_field_groups=f['group_checks'],
        unmodified_raw_difference_groups=sum(diff.values()),raw_counts=dict(diff),survival_window=[315,320],
        live_decisions=len(menus)+len(hand['states']),menu_entries=total,targeted_commands=branches,
        live_public_forecast_totals=[22,22,18,18],attack_inputs=[r['command'] for r in survival['original_targets_hit']],
        next_actual_terminal=321,triggered_gameplay_change=False)
    c.write(HERE/'SUMMARY.json',summary)
    files={q.name:c.sha(q) for q in sorted(HERE.iterdir()) if q.is_file() and q.name!='FILES.json'}
    dep=c.read(PRIOR/'FILES.json')
    assert all(c.sha(PRIOR/f)==h for f,h in dep['files'].items())
    c.write(HERE/'FILES.json',dict(files=files,signature=sig,parent_whole_game_files=c.sha(PRIOR/'FILES.json')))
    print(len(files),c.sha(HERE/'FILES.json'),summary,flush=True)


if __name__=='__main__':run()
