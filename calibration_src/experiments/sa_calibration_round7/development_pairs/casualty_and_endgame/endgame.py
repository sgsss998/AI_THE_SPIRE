"""Compare the joined F50/F51 decisions with their separately saved original recordings."""
import json
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..three_key_endgame import compare as twins,cultist_pair as belt,dream_verify as dream
from . import campaign,edition

def run(label):
    files=campaign.files;sig=edition.interface_signature().state_sha256
    plan={'terminal':(twins.run,'edition','TWINS_COMPARE.json'),'belt':(belt.run,'belt_edition','CULTIST_PAIRED.json'),'dream':(dream.run,'edition','DREAM_CHECKS.json')}
    fn,variable,name=plan[label]
    reference=files.read(twins.HERE/name) if label!='terminal' else {k:v for k,v in files.read(campaign.HERE.parent/'joint_discovery_replay/TERMINAL51.json').items() if k!='signature'}
    def save(path,data):
        key={'belt':'version','dream':'signature'}.get(label)
        if key:
            expected={**reference,key:sig};assert json.loads(json.dumps(data))==expected,label
        else:assert data==reference and not data['issues']
        files.write(campaign.HERE/name,dict(**data,combined_signature=sig))
    copy=SimpleNamespace(read=files.read,sha=files.sha,write=save)
    bind(fn,campaign=copy,**{variable:edition})()
if __name__=='__main__':
    import sys
    for n in sys.argv[1:]:run(n)
