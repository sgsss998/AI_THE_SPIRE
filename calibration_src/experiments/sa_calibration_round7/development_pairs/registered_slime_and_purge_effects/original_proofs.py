"""Transfer a physical adjudication only when each observed decision and every discrepancy is identical."""
from pathlib import Path
import gzip,json
from . import run,edition
from ..registered_match_recording import recover
from ... import campaign as files
CASES={18:('registered_split_slime_terminal','RESULT.json'),19:('registered_louse_dagger_turn','AUDIT.json'),
       20:('registered_mushroom_fruit','AUDIT.json'),21:('registered_round21_wake','AUDIT.json')}
def load(p):return json.loads(gzip.decompress(p.read_bytes()))
def compare(n,current,baseline,proof):
    p=load(baseline);c=load(current);ad=files.read(proof)
    assert c['signature']['state_sha256']==edition.interface_signature().state_sha256 and p['signature']['state_sha256']==ad['signature']
    assert c['rows']==p['rows'] and c['unbound_or_different']==p['unbound_or_different'] and c['terminal_pairs']==p['terminal_pairs']
    for k in ('journal_sha256','checked_original_inputs','original_inputs','field_group_checks','measured_fields','raw_exact_differences'):
        assert c[k]==p[k],(n,k)
    assert c['checked_original_inputs']==c['original_inputs'] and c['naturally_replayed'] and c['terminal_pairs'] and ad['inputs']==c['original_inputs']
    if n in (18,20,21):
        channels=ad['channels_after' if n==20 else 'channels']
        assert channels['all_checks_pass'] and not any(channels['remaining'].values())
    else:assert ad['unexplained']==0
    return dict(seed=c['seed'],source_journal=c['journal_sha256'],decision_count=len(c['rows']),groups=c['field_group_checks'],
                original_adjudication=files.sha(proof),reference=files.sha(baseline),replay=files.sha(current),
                endpoint=c['terminal_pairs'],all_decisions_equal=True)
if __name__=='__main__':
    rows={}
    for n,(folder,name) in CASES.items():
        root=run.HERE.parent/folder;p=Path('REPLAY18_slimes02.json.gz') if n==18 else Path('originals')/f'{n}.json.gz'
        rows[n]=compare(n,run.HERE/p,root/p,root/name)
    files.write(run.HERE/'ORIGINAL_PROOFS.json',dict(signature=edition.interface_signature().state_sha256,samples=rows,checked_inputs=sum(r['decision_count'] for r in rows.values()),field_groups=sum(r['groups'] for r in rows.values())))
    print([(i,r['decision_count'],r['groups']) for i,r in rows.items()],flush=True)
