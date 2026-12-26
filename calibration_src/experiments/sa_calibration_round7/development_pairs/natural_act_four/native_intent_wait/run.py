"""Record true original attack numbers after the same policy decision, with no state mutation or desktop interaction."""
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .. import arena,normal_client,victory_retail
from ..native_resume import run as saves

HERE=Path(__file__).resolve().parent

def run(which):
    assert which in ('floor1','floor27')
    label='attack-wait-'+which
    with TemporaryDirectory() as tmp:
        peer=Path(tmp)/'independent.py';text=(arena.HERE/'victory_peer.py').read_text();base="            d=plan[index];card="
        assert text.count(base)==1
        text=text.replace(base,"            if needs_wait(index,game,journal):continue\n"+base)
        text=(HERE/'intercept.py').read_text()+'\n'+text
        if which=='floor27':
            s="did_boot=False;index=0;";assert text.count(s)==1;text=text.replace(s,"did_boot=True;index=cfg['offset'];")
        peer.write_text(text)
        if which=='floor1':
            def prepare(seed,label,sources,requested,plan):return normal_client.run(seed,label,sources,peer,plan)
            cap=7
        else:
            checkpoint=arena.HERE/'native_checkpoints/heart-full-f27-111.autosave.gz'
            prepare=partial(saves.driver,save=checkpoint,offset=335,peer_override=peer)
            cap=339
        replay=bind(victory_retail.run,live=SimpleNamespace(run=prepare));replay('ACT4_FURTHEST.json',cap,label)
        if which=='floor27':saves.describe(label,checkpoint,335)
if __name__=='__main__':run(sys.argv[1])
