"""Drive unmodified smith selection, cancel, preview, physical potion rejection/discard and upgrade confirmation."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import json,time
from ..campfire_inventory import original as rest
from . import source

def run(spec):
    i,slot,preview=spec;p=source.HERE/f'SMITH_{i}_{slot}_{preview}.json';c=source.files.read(source.HERE/f'CASE_{i}.json')
    if p.is_file():return
    b=c['snapshot_before'];job=c['job'];e=source.parent.make_engine(process_words=job['process_rng']['initial_words'],purchase_sound=job['process_rng']['shop_pitch'])
    names=e._source._backend.CARD_IDS;cfg=dict(seed=str(job['seed']),stats=b['resources'],keys=b['keys'],held=[[rest.retail_relic(k),v] for k,v in b['relics']],deck=[[names[k-1],u] for k,u in b['deck']],belt=c['inventory'][:len(b['belt'])]);
    action='potion discard '+str(slot);reject='reject '+str(slot)
    middle=[reject,action,'slot2'] if not preview else ['slot2',reject,action]
    script=['smith','back','smith','slot1','undo']+middle+['confirm']
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,script=script,display=display)));return ['-Dspire.r7.rest='+str(root/'plan')]
    peer=(rest.HERE/'peer.py').read_text().replace('buf=bytearray();rows=[];','buf=bytearray();rows=[];errors=[];pending=False;').replace('last=last)))','last=last,errors=errors)))')
    peer=peer.replace("if not raw.get('ready_for_command'):continue", """if raw.get('error'):
                if not pending:raise ValueError(raw['error'])
                errors.append(raw['error']);pending=False;last_state=None;print('state',flush=True);continue
            if pending or not raw.get('ready_for_command'):continue""")
    peer=peer.replace("cmd=target\n", "if target.startswith('reject '):\n                    pending=True;cmd='potion use '+target.split()[1]\n                else:cmd=target\n")
    with TemporaryDirectory() as tmp:
        text=Path(tmp)/'peer.py';text.write_text(peer)
        launch=rest._local_dependencies(rest.live.run,time=SimpleNamespace(monotonic=lambda:time.monotonic()/3,sleep=time.sleep))
        try:r=launch(job['seed'],f'full-smith-{i}-{slot}-{preview}',[rest.HERE/'RestPosition.java'],text,prepare)
        except Exception as exc:source.files.write(source.HERE/f'FAILED_SMITH_{i}_{slot}_{preview}.json',dict(error=str(exc),cfg=cfg));return
        r.update(source_case=source.files.sha(source.HERE/f'CASE_{i}.json'),cfg=cfg,script=script,spec=spec,peer=source.files.sha(text));r.pop('last',None)
        assert len(r['errors'])==1 and r['rows'][-1]['belt'][slot][0]=='Potion Slot'
        source.files.write(p,r);print(i,slot,preview,r['status'],flush=True)
if __name__=='__main__':
    jobs=[]
    for p in source.HERE.glob('CASE_*.json'):
        c=source.files.read(p)
        if c['actual_page']=='PERMANENT_CARD_GRID':jobs.extend((c['index'],i,j) for i,x in enumerate(c['inventory']) if x for j in (0,1))
    with ProcessPoolExecutor(max_workers=1) as w:list(w.map(run,jobs))
