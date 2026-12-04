"""Extract the original three Forethought decisions, object UUIDs and native bottom-of-deck receipt."""
from hashlib import sha256
from pathlib import Path
import json,tarfile
from ..registered_slime_and_purge_effects import run as parent
from ... import campaign as files
HERE=Path(__file__).resolve().parent
def run():
    archive=HERE.parent/'registered_emerald_comparison/ORIGINAL_RANDOM22.tar.gz'
    with tarfile.open(archive) as t:
        read=lambda k:t.extractfile(k).read()
        text=read('ACTIONS.jsonl');rows=[json.loads(l) for l in text.splitlines()];result=json.loads(read('RESULT.json'))
        assert result['status']=='natural_terminal' and result['actions']==len(rows)==255 and sha256(text).hexdigest()==result['trace_sha256']
        proof=[]
        for line in read(next(k for k in t.getnames() if k.endswith('native_oracle.jsonl'))).splitlines():
            n=json.loads(line);d=n['data']
            if n['kind'] in ('native_public_placement_selected','native_public_deck_inserted','native_public_placement_returned') and d.get('mechanism')=='Forethought':proof.append(n)
    states=rows[238:242];assert [r['command'] for r in states[:3]]==['play 5','key CARD_1','key CONFIRM'] and len(proof)==3
    g=states[0]['before']['raw']['game_state'];sel=states[2]['before']['raw']['game_state']['screen_state'];u=sel['selected'][0]['uuid']
    assert all(d['data']['card']['uuid']==u for d in proof) and proof[1]['data']['from_bottom']==0
    assert [c['id'] for c in sel['hand']]==['Dazed','Strike_G','Dazed','Dazed','Strike_G']
    model=HERE.parent/'registered_round22_original/MODEL_22.json'
    ref=files.read(model);obs=ref['observations']['241']['before']
    files.write(HERE/'CASE.json',dict(seed=g['seed'],archive=files.sha(archive),journal=result['trace_sha256'],original_actions=255,rows=states,oracle=proof,
        model_input=files.sha(model),parent=ref['signature'],model_hand=obs['cards'][0],model_public=obs['actions'],source_replay=files.sha(parent.HERE/'originals/22.json.gz')))
if __name__=='__main__':run()
