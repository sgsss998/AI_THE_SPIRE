"""Resolve the last Match and Keep animation and the typed Draw Card alias using original captures."""
from copy import deepcopy
from pathlib import Path
import gzip
import json

from experiments.sa_calibration_round3.fresh import replay as view
from ..original_predator_power import audit as power
from . import recover

native = recover.native

def captures(path, transitions):
    packets = native.rows(path / 'packets.jsonl')
    observer, = path.glob('native_oracle/*/native_oracle.jsonl')
    native.bind_native(transitions, {(x['session'], x['sequence']):x for x in packets},
                       [observer], native.read(path/'START_INPUT.json')['launch_id'])
    return dict(view.NATIVE)

def original(cap, snap):
    return cap[snap['session'], snap['sequence']]

def board(path, source, choice):
    result = native.read(path/'RESULT.json')
    assert result['status'] == 'original_board_settled' and result['seed'] == 2216956353112528563
    commands = native.rows(path/'ACTIONS.jsonl')
    assert [r['command'] for r in commands[:45]] == [r['command'] for r in source[:45]]
    assert len(commands) == 45 + (choice is not None)
    if choice is not None:
        assert commands[-1]['command'] == f'choose {choice}'
    early, settled = native.rows(path/'BOARD_WAIT.jsonl')
    assert (early['phase'], settled['phase']) == ('residual','leave')
    assert (early['command_count'], settled['command_count']) == (45, len(commands))
    row = dict(command='wait', before=early['snapshot'], after=settled['snapshot'])
    before, after = row['before'], row['after']
    assert before['sequence']+1 == after['sequence'] and before['session'] == after['session']
    cap = captures(path, commands+[row])
    pre, post = (original(cap, x)['public_ui'] for x in (before,after))
    assert pre['kind']=='EVENT' and not pre['decision_boundary'] and pre['status']=='not_visible_or_transition'
    assert post['kind']=='EVENT' and post['decision_boundary'] and post['fields']['event_class'].endswith('.GremlinMatchGame')
    assert post['fields']['dialogs'][0]['options'] == [dict(is_disabled=False,msg='[Leave]',slot=0)]
    _, a, b = recover.canonical(row)
    _, ref_a, ref_b = recover.canonical(source[45])
    assert a == ref_a and b == ref_b
    archive = recover.HERE / f'ORIGINAL18_{path.name}.tar.gz'
    return dict(attempt=path.name, last_command=choice, full_inputs=len(commands),
                before=before['raw_hash'], after=after['raw_hash'], original=native.digest(archive))

def alias(group, raw):
    if not group or 'drawcardnextturn' not in group['model'] or 'drawcard' in group['model']:
        return False
    count = group['model']['drawcardnextturn']
    typed = [x for x in raw['player']['powers'] if x['id']=='Draw Card']
    mapped = {('drawcard' if k=='drawcardnextturn' else k):v for k,v in group['model'].items()}
    return (len(typed)==1 and typed[0]['class']=='com.megacrit.cardcrawl.powers.DrawCardNextTurnPower'
            and typed[0]['amount']==count and mapped==group['original'])

def audit(path):
    folder = recover.FOLDER/'slimes02'
    source = native.rows(folder/'ACTIONS.jsonl')
    result = json.loads(gzip.decompress(path.read_bytes()))
    assert source[45]['command']=='choose 0' and result['journal_sha256']==native.digest(folder/'ACTIONS.jsonl')
    assert len(source)==result['original_inputs']==290 and result['seed']==2216956353112528563
    scenarios = [board(recover.FOLDER/n, source, choice) for n,choice in (('last_auto',None),('last_5',5),('last_9',9))]
    cap = captures(folder, source)
    names = power.rules()
    reasons, remaining = [], []
    for finding in result['unbound_or_different']:
        ix = finding['index']
        if ix==46 and finding['kind']=='missing':
            opts = finding['evidence']
            row = result['rows'][45]
            next_row = result['rows'][46]
            assert row['page']=='MATCH_COMPLETE' and row['status']=='executed' and not row['before']
            assert row['after']==next_row['before']=={'page':{'model':5,'original':1}}
            assert next_row['status']=='presentation_ack' and next_row['public_action'] is None and not next_row['after']
            assert not result['rows'][47]['before']
            assert [o['retail_action'] for o in opts]==list(range(111,120))
            raw = source[45]['before']
            assert not original(cap,raw)['public_ui']['decision_boundary']
            reasons.append(dict(index=ix,rule='closing_board_after_fifth_pair',raw=raw['raw_hash']))
            continue
        fields = dict(finding.get('fields',{}))
        group = fields.get('all_player_powers')
        if group:
            raw = source[ix-1][finding['phase']]
            capture = original(cap,raw)
            if alias(group,capture):
                changed = deepcopy(group)
                changed['model']['drawcardnextturn']+=1
                assert not alias(changed,capture)
                changed=deepcopy(capture)
                next(p for p in changed['player']['powers'] if p['id']=='Draw Card')['class']='other'
                assert not alias(group,changed)
                fields.pop('all_player_powers')
                reasons.append(dict(index=ix,phase=finding['phase'],rule='original_power_id_class_and_amount',raw=raw['raw_hash']))
                if not fields:continue
                finding={**finding,'fields':fields}
        remaining.append(finding)
    return dict(seed=result['seed'],signature=result['signature'],original_actions=len(source),
                replayed=result['checked_original_inputs'],raw_replay=native.digest(path),
                raw_findings=len(result['unbound_or_different']),matched_groups=reasons,
                board_branches=scenarios,power_rule=names,remaining=remaining,
                first_remaining=remaining[0] if remaining else None,
                passed=result['checked_original_inputs']==len(source) and bool(result['terminal_pairs']) and not remaining)

if __name__=='__main__':
    import sys
    root=Path(sys.argv[1]) if len(sys.argv)>1 else recover.HERE
    verdict=audit(root/'REPLAY18_slimes02.json.gz')
    (root/'GROUNDED18.json').write_text(json.dumps(verdict,ensure_ascii=False,indent=2)+'\n')
    print('first remaining',verdict['first_remaining'] and verdict['first_remaining']['index'],
          'matched',len(verdict['matched_groups']),'remaining',len(verdict['remaining']),flush=True)
