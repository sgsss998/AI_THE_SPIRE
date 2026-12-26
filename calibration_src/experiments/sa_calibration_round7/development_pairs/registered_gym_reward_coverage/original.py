"""Continue the real post-fight autosave and take the missing bottle controls without changing its contents."""
import json,sys
from .survey import HERE,arena,campaign
from ..natural_act_four.native_resume import run as resume

SCRIPTS={
    'overview':['gold','take','drink','open','claim_last','leave'],
    'cards':['gold','take','open','drink','back','open','claim_first','leave'],
    'discard':['gold','take','open','discard','back','leave'],
}
def run(label):
    save=arena.HERE/'native_checkpoints/heart-full-f20-111.autosave.gz'
    meta=campaign.files.read(save.with_suffix('').with_suffix('.json'))
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(script=SCRIPTS[label],seed=991784430,display=display)))
        return []
    out=resume.driver(991784430,'floor20-four-cards-'+label,[],HERE/'peer.py',prepare,
                      save=save,offset=264,peer_override=HERE/'peer.py')
    out.update(save_sha256=meta['native_save_sha256'],script=SCRIPTS[label])
    campaign.files.write(HERE/f'ORIGINAL_{label}.json',out)
    print(label,out['status'],[(r['screen'],r['belt'],r.get('sent')) for r in out['rows']],flush=True)
    assert out['status']=='matched' and out['rows'][-1]['screen']=='MAP'
if __name__=='__main__':
    for x in sys.argv[1:] or SCRIPTS:run(x)
