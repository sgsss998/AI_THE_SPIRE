"""Buy each registered relic in the original shop and retain its first actionable follow-up."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
import sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_shop_frontiers import original as source

HERE=Path(__file__).resolve().parent


def run(args):
    idx,slot=args
    pos,case,cfg=source.setup(idx,slot)
    bought=cfg['plan'][1].split(':',1)[1]
    def record(seed,label,java,original,prepare):
        text=original.read_text().replace("page not in ('SHOP_SCREEN','SHOP_ROOM')",
            "page not in ('SHOP_SCREEN','SHOP_ROOM','COMBAT_REWARD','CARD_REWARD','GRID')")
        marker="            if state==previous:continue"
        extra="""            if len(rows)==2:
                expected=cfg['plan'][1].split(':',1)[1]
                if expected not in dict(state['relics']) or 'choose' not in rows[1]['cmd']:continue
                if expected in ('Cauldron','Orrery') and page!='COMBAT_REWARD':continue
                if expected==\"DollysMirror\" and page!='GRID':continue
                if expected=='War Paint' and sum(x[1] for x in state['deck'])<=sum(x[1] for x in rows[1]['deck']):continue
                rows.append(dict(state,label='after_receipt'));return save('settled')
"""
        assert marker in text
        with TemporaryDirectory() as t:
            peer=Path(t)/'peer.py'
            peer.write_text(text.replace(marker,extra+marker))
            doc=source.live.run(seed,label+'-relic',java,peer,prepare)
            doc['acquisition_peer']=source.files.sha(peer)
            return doc
    with TemporaryDirectory() as t:
        root=Path(t)
        (root/'Inventory.inc').write_bytes((source.HERE/'Inventory.inc').read_bytes())
        bind(source.run,HERE=root,live=SimpleNamespace(run=record))(idx,slot)
        file=root/f'RETAIL_{idx:04}_slot{slot}.json.gz'
        result=json.load(gzip.open(file))
        assert result['status']=='settled' and len(result['rows'])==3
        (HERE/file.name).write_bytes(file.read_bytes())
        q=result['rows'][-1]
        print(idx,bought,q['page'],q['gold'],q['choices'],flush=True)


if __name__=='__main__':
    cases=[tuple(map(int,s.split(':'))) for s in sys.argv[1:]]
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(run,cases))
