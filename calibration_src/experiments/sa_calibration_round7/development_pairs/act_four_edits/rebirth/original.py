import gzip,json
from pathlib import Path
from ...event_deck_selection import live
HERE=Path(__file__).resolve().parent
def run(label,after):
    commands=['@Well Laid Plans','@RitualDagger/0','@RitualDagger/1','@RitualDagger/2','end',*after]
    def start(root,display):
        (root/'native-plan').write_text(json.dumps(dict(display=display,commands=commands)));return ['-Dspire.r7.picker='+str(root)]
    r=live.run(35,'rebirth-'+label,[HERE/'FixtureAwakened.java',HERE/'PickerClick.java'],HERE/'peer.py',start)
    with gzip.open(HERE/(label+'.json.gz'),'wt') as f:json.dump(r,f)
    print(label,len(r['rows']),r['reason'],flush=True)
    assert r['reason']=='complete',r['reason']
if __name__=='__main__':
    run('empty',['confirm']);run('pointer',['choose 0','replace 1','undo','choose 2','confirm'])
