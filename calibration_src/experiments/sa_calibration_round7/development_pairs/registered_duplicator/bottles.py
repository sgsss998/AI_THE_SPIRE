"""Inspect each permanent bottle binding independently of card names and grid order."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bowl_following.retail import replace
from . import original
from .source import HERE,FILES

def capture(index,pos):
    real=original.live.run
    archive=HERE/f'BOTTLES_{index}_{pos}.json'
    def run(seed,label,sources,peer,prepare):
        with TemporaryDirectory() as tmp:
            helper=Path(tmp)/'peer.py'
            code=replace(peer.read_text(),"            if rows and rows[-1]['state']==state:continue",
                         "            if not (root/'bottles').is_file():continue\n"
                         "            obs=json.loads((root/'bottles').read_bytes())\n"
                         "            if [c[0] for c in obs['deck']]!=[c[2] for c in deck]:continue\n"
                         "            state['observer']=obs\n            if rows and rows[-1]['state']==state:continue")
            helper.write_text(code)
            rec=real(seed,label+'-observed',sources+[HERE/'Bottles.java'],helper,
                     lambda folder,display:prepare(folder,display)+['-Dr7.duplicator.observe='+str(folder/'bottles')])
        seq=rec['rows']
        a,b=seq[0]['state']['observer'],seq[-1]['state']['observer']
        assert a['bottles']==b['bottles'] and a['deck']==b['deck'][:-1]
        assert [a[x] for x in ('misc0','misc1','count')]==[b[x] for x in ('misc0','misc1','count')]
        assert b['deck'][-1][1:4]==[False]*3 and b['deck'][-1][4]==a['deck'][pos][4]
        assert a['deck'][pos][0] in a['bottles'].values()
        return rec
    def write(path,data):
        assert path==HERE/f'RETAIL_{index}_{pos}.json'
        FILES.write(archive,data)
    proxy=SimpleNamespace(read=FILES.read,sha=FILES.sha,write=write)
    bind(original.run,live=SimpleNamespace(run=run),FILES=proxy)(index,pos)

if __name__=='__main__':
    import sys
    capture(*map(int,sys.argv[1:]))
