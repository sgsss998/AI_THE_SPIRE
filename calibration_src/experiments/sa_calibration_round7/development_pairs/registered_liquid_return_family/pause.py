"""Hold an unchanged player decision until the native fading corpse clears its power display."""
import json
from types import SimpleNamespace
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import causal_original,original,source

def run(i,pos=None):
    h=source.HERE;peer=h/'pause_peer.py'
    def play(seed,label,classes,ignored,prepare):
        def setup(root,display):
            args=prepare(root,display)
            c=json.loads((root/'plan').read_text());c['hold']=dict(after_actions=1,seconds=12)
            (root/'plan').write_text(json.dumps(c));return args
        return original.live.run(seed,'pause-'+label,classes,peer,setup)
    def record(path,doc):
        a,b=doc['hold_observations']
        def semantic(r):
            row=dict(r)
            row.pop('actors');row.pop('wire');row.pop('witness')
            return row
        def alive(r):return [m for m in r['actors'] if not m['is_gone']]
        def dead(r):return [{p['id']:p['amount'] for p in m['powers']} for m in r['actors'] if m['is_gone']]
        assert semantic(a)==semantic(b) and alive(a)==alive(b)
        assert a['wire']['game_state']['combat_state']['hand']==b['wire']['game_state']['combat_state']['hand']
        for k in ('ai','shuffle','card','hand','draw','discard','exhaust','belt','turn','powers'):assert a['witness'][k]==b['witness'][k]
        assert dead(a)!=dead(b)
        doc.update(peer=source.files.sha(peer),same_command=a['command'],before=dead(a),after=dead(b))
        source.files.write(h/(f'WAIT_{i}.json' if pos is None else f'WAIT_{i}_{pos}.json'),doc)
    files=SimpleNamespace(read=source.files.read,sha=source.files.sha,write=record)
    proxy=SimpleNamespace(HERE=h,files=files)
    parent=SimpleNamespace(**{k:getattr(original,k) for k in ('run','room','cards')},live=SimpleNamespace(run=play))
    return bind(causal_original.run,source=proxy,original=parent)((i,pos))

if __name__=='__main__':
    import sys
    for x in sys.argv[1:]:print(run(int(x.split(':')[0]),int(x.split(':')[1]) if ':' in x else None),flush=True)
