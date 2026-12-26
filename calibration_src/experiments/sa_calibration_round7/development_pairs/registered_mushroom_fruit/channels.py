"""Count differences in observations, available actions and other checks for the same replay."""
from collections import Counter

ACTION_FIELDS=('missing','unbound','unmatched_model_actions')

def item_key(f):
    return (f.get('index'),f.get('kind'),f.get('phase'))

def summarize(report,remaining,reviewed):
    state=report['raw_exact_differences']
    if any(v['kind']!='state' for v in state):raise ValueError('Unexpected kind in raw state-field differences')
    rights=[dict(index=r['index'],kind=k,evidence=r['action_review'][k]) for r in report['rows']
            if r.get('action_review') for k in ACTION_FIELDS if r['action_review'].get(k)]
    all_effective=report['unbound_or_different']
    known=Counter(map(item_key,all_effective));outstanding=Counter(map(item_key,remaining))
    verified=Counter(map(item_key,reviewed))
    if outstanding+verified!=known:
        raise ValueError('Every observed difference must be counted or explicitly verified')
    if any(not (f.get('rule') and f.get('capture')) for f in reviewed):
        raise ValueError('Reviewed difference missing its original observation and rule')
    if any(f['kind'] in ACTION_FIELDS and not any(item_key(f)==item_key(r) for r in rights) for f in all_effective):
        raise ValueError('Action comparison cannot be traced to the individual decision')
    def counts(findings):
        kinds=Counter(v['kind'] for v in findings)
        return dict(state=kinds['state'],actions=sum(kinds[k] for k in ACTION_FIELDS),
                    other=sum(n for k,n in kinds.items() if k!='state' and k not in ACTION_FIELDS))
    return dict(raw_state=len(state),raw_action_findings=len(rights),raw_rights=rights,
                combined_before_review=counts(all_effective),remaining=counts(remaining),
                all_checks_pass=not remaining and report['naturally_replayed'] and
                report['checked_original_inputs']==report['original_inputs'])
