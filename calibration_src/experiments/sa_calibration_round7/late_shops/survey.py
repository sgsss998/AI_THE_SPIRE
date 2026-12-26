from collections import Counter
from pathlib import Path
from experiments.sa_calibration_round6.reference import write
from ..shop_range import audit
from .. import targeted_hand_and_cage as reference
HERE=Path(__file__).parent

def main():
    cases=[audit.one((r,reference.__name__)) for r in audit.inputs(46)]
    write(HERE/'BASELINE.json',cases)
    for case in cases:
        incomplete=[(r['step'],r['page'],r['missing_affordable'],r['belt'],r['held']) for r in case['cases'] if r['gaps']]
        print(case['seed'],len(incomplete),incomplete[:1],flush=True)
if __name__=='__main__':main()

def all_gap_rows(label):
    import gzip,json
    root=audit.HERE.parent/'runs'/label
    for path in sorted(root.glob('shard-*.jsonl.gz')):
        with gzip.open(path,'rt') as stream:
            for line in stream:
                row=json.loads(line)
                if audit.GAP in row.get('action_gap_counts',{}):yield row
