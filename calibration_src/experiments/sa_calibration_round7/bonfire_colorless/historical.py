"""Read one fully recorded original Bonfire sacrifice, preserving physical card identity."""
import json
from experiments.policy_grid_integration.verify import ARCHIVE, ROOT
from experiments.sa_calibration_round6.reference import read,sha,write
from .verify import HERE

def run():
    meta=read(ROOT/'experiments/policy_grid_integration/RESULT.json')
    rec,=[x for x in meta['native_confirmations'] if x['origin']=='bonfire']
    archive=read(ROOT/'experiments/public_grid_confirmation/RESULT.json')
    frames=ARCHIVE/rec['native_source']
    assert sha(frames)==archive['source_hashes'][rec['native_source']]
    expected=set(rec['native_sequences'])
    data=[]
    with frames.open() as f:
        for l in f:
            r=json.loads(l)
            if r['sequence'] in expected:
                raw=r['raw'];g=raw['game_state'];view=g['screen_state']
                data.append(dict(sequence=r['sequence'],seed=g['seed'],floor=g['floor'],phase=g['screen_type'],hp=g['current_hp'],
                                 commands=raw['available_commands'],deck=[(c['id'],c['uuid']) for c in g['deck']],
                                 offered=[(c['id'],c['uuid']) for c in view.get('cards',[])],confirmation=view.get('confirm_up')))
    a,b,c,d=data
    assert [r['phase'] for r in data]==['GRID','GRID','EVENT','MAP']
    assert len(a['offered'])==12 and a['offered']==b['offered'] and a['deck']==b['deck']
    assert not a['confirmation'] and 'cancel' not in a['commands'] and b['confirmation'] and {'cancel','confirm'}<=set(b['commands'])
    selected=a['offered'][0]
    assert selected==a['deck'][1] and c['deck']==a['deck'][:1]+a['deck'][2:] and c['deck']==d['deck']
    assert all(r['hp']==58 and r['seed']==54071501 and r['floor']==2 for r in data)
    write(HERE/'ORIGINAL_JOURNAL.json',dict(file_hash=sha(frames),scope='archived native natural game; one basic offering',
          selected=selected,cleanup='deck identity compared by native UUID',frames=data))
if __name__=='__main__':run()
