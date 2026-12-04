"""Bind each natural decision to its two independently recorded, bracketed native snapshots."""
import gzip,json,tarfile
from hashlib import sha256
from .original import HERE,files
from ..registered_turns_and_wheel import run as parent
INDICES=(91,92,93,94,112,113,114,115,123,124,131,132)
def run():
    tar=HERE.parent/'registered_emerald_comparison/ORIGINAL_RANDOM23.tar.gz';current=parent.HERE/'originals/23.json.gz'
    with tarfile.open(tar) as pack:
        def blob(k):return pack.extractfile(k).read()
        journal=blob('ACTIONS.jsonl');rows=[json.loads(l) for l in journal.splitlines()];result=json.loads(blob('RESULT.json'))
        assert result['status']=='natural_terminal' and result['actions']==len(rows)==132 and result['trace_sha256']==sha256(journal).hexdigest()
        pos={r[k]['raw']['capture_alignment']['native_record_sequence'] for r in rows if r['index'] in INDICES for k in ('before','after')}
        oracle=next(k for k in pack.getnames() if k.endswith('native_oracle.jsonl'))
        snapshots={}
        for l in blob(oracle).splitlines():
            r=json.loads(l)
            if r['seq'] not in pos:continue
            d=r['data'];assert d['observed_bracket_equal'] and d['pre']==d['post'] and d['pre_native_sha256']==d['post_native_sha256']
            snapshots[r['seq']]=dict(capture=d['capture_id'],sha256=d['pre_native_sha256'],state=d['pre'])
        assert set(snapshots)==pos
    report=json.load(gzip.open(current))
    assert len(report['rows'])==132 and report['journal_sha256']==result['trace_sha256']
    sources={}
    for i in INDICES:
        rec=rows[i-1];w={}
        for k in ('before','after'):
            snap=rec[k];join=snap['raw']['capture_alignment'];d=snapshots[join['native_record_sequence']]
            assert join['status']=='recorded_equal' and join['capture_id']==d['capture']
            native=d['state'];g=snap['raw']['game_state'];cb=g.get('combat_state') or {}
            assert g['current_hp']==native['player']['hp']
            assert sum(m['current_hp']>0 for m in cb.get('monsters',[]))==sum(m['hp']>0 for m in native['monsters'])
            w[k]=dict(raw=snap['raw'],native_sha=d['sha256'],capture=d['capture'],actors=native['monsters'],player=native['player'],native_turn=native['turn'])
        sources[i]=dict(command=rec['command'],aid=rec['aid'],legal=rec['legal'],**w)
    files.write(HERE/'SOURCE.json',dict(seed=report['seed'],edition=report['signature']['state_sha256'],journal=report['journal_sha256'],archive=files.sha(tar),
        baseline=files.sha(current),original_inputs=len(rows),terminal=report['terminal_pairs'],old_findings=report['unbound_or_different'],selected=sources))
    print('Bracketed captures',len(pos),flush=True)
if __name__=='__main__':run()
