"""Observe card-copy creation and gain in the original with registered MathUtils words."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import json,gzip,sys
from . import original,branches

def run(index,pick,words):
    src=original.source
    def live(seed,label,java,peer,prepare):
        def stage(root,display):
            return [*prepare(root,display),'-Dr7.mirrorProbe='+str(root/'mirror-process'),'-Dr7.choiceWords='+','.join(map(str,words))]
        text=peer.read_text()
        marker="target.write_text(json.dumps(dict(status=status,error=error,rows=rows,errors=errors,last=diagnostic)));target.replace(root/'result')"
        new="""out=dict(status=status,error=error,rows=rows,errors=errors,last=diagnostic)
        if status=='settled':out['mirror']=json.loads((root/'mirror-process').read_bytes())
        target.write_text(json.dumps(out));target.replace(root/'result')"""
        assert text.count(marker)==1
        with TemporaryDirectory() as temp:
            path=Path(temp)/'peer.py';path.write_text(text.replace(marker,new))
            return src.live.run(seed,label+'-copy-rng',java+[original.HERE/'MirrorProcess.java'],path,stage)
    with TemporaryDirectory() as temp:
        root=Path(temp)
        proxy=SimpleNamespace(**dict(vars(src),live=SimpleNamespace(run=live)))
        original.bind(branches.run,HERE=root,source=proxy)((index,pick))
        file=root/f'COPY_{index}_{pick}.json.gz';doc=json.load(gzip.open(file))
        assert doc['status']=='settled' and 'acquired' in doc['mirror']
        target=original.HERE/f'DUPLICATE_STREAM_{index}_{pick}.json.gz';target.write_bytes(file.read_bytes())
        print(index,pick,doc['mirror'],flush=True)
if __name__=='__main__':
    for spec in sys.argv[1:]:
        idx,pick=map(int,spec.split(':'))
        run(idx,pick,(1029037517362097213,8867993811828492823))
