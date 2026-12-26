"""Record the exact original call sites and elapsed frames for an acquired Mirror card."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import gzip
import json
from . import mirror_process,original

WORDS=(1029037517362097213,8867993811828492823)

def run(case):
    index,pick,repeat=case
    out=original.HERE/f'MIRROR_TRACE_{index}_{pick}_{repeat}.json.gz'
    if out.is_file():return
    with TemporaryDirectory() as folder:
        root=Path(folder)
        code=(original.HERE/'MirrorProcess.java').read_text()
        for before,after in (
            ('    static boolean tracking;', (original.HERE/'MirrorTrace.inc').read_text()+'\n    static boolean tracking;'),
            ('tracking=true;record=', 'startTrace();tracking=true;record='),
            ('record.add("after_copy_queued",words());','record.add("after_copy_queued",words());record.addProperty("queued_frame",frame-firstFrame);'),
            ('if(active)record.add("before_effect_update",words());','if(active){record.add("before_effect_update",words());record.addProperty("gain_frame",frame-firstFrame);}'),
            ('active=false;record.add("acquired",words());','active=false;record.add("acquired",words());finishTrace();')):
            assert code.count(before)==1
            code=code.replace(before,after)
        (root/'MirrorProcess.java').write_text(code)
        proxy=SimpleNamespace(**dict(vars(original),HERE=root))
        original.bind(mirror_process.run,original=proxy)(index,pick,WORDS)
        path=root/f'DUPLICATE_STREAM_{index}_{pick}.json.gz'
        data=json.load(gzip.open(path))['mirror']
        assert data['queued_frame']==0 and data['gain_frame']>0 and data['stack_trace']
        out.write_bytes(path.read_bytes())
        print(index,pick,repeat,data['gain_frame'],len(data['stack_trace']),flush=True)

if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(run,[(i,j,k) for k in (1,2) for i,j in ((4398,1),(5748,0),(5748,2))]))
