"""Repeat only missing original branches or those captured before their fixture was finalized."""
import gzip
import json
from .cultist_original import HERE,TRIALS,run,campaign
def refresh():
    verified=campaign.sha(HERE/'NativeCultists.java')
    for name in TRIALS:
        path=HERE/'cultist_retail'/f'{name}.json.gz'
        if path.exists():
            with gzip.open(path,'rt') as fd:old=json.load(fd)
            initial=old['rows'][0]['snapshot']['game_state']['combat_state']
            powers={p['id']:p['amount'] for p in initial['player']['powers']}
            if old['fixture_sources']['NativeCultists.java']==verified and powers.get('Wraith Form v2')==-1 and powers.get('Retain Cards')==1:continue
        run(name)
if __name__=='__main__':refresh()
