"""Use the same official boss, but use Nightmare before harming the surviving Awakened One."""
import gzip
import json
from .source import HERE,EXISTING
from ..event_deck_selection import live
def run(branch,choice):
    commands=['play 1 0','play 1 1','play 1',f'choose {choice}','potion discard 0','confirm','end']
    def setup(root,display):
        (root/'native-plan').write_text(json.dumps(dict(display=display,commands=commands)))
        return []
    r=live.run(35,'dream-first-'+branch,[EXISTING/'FixtureAwakened.java'],HERE/'dream_peer.py',setup)
    assert r['reason']=='complete',(r['reason'],len(r['rows']))
    with gzip.open(HERE/('DREAM_NATIVE_'+branch+'.json.gz'),'wt') as fd:json.dump(r,fd)
    print(branch,len(r['rows']),flush=True)
if __name__=='__main__':
    run('one',1);run('two',2)
