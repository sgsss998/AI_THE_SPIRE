"""Choose Fight in the original event before the real enemies are killed and its Red Mask is generated."""
import json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_bandit_mask_loot import original as prior
from ..registered_bowl_following.retail import replace
from .source import HERE,files
def run(mode):
    p=HERE/'INPUT_4303.json';d=files.read(p);base=prior.source.HERE
    choices=['mask','ordinary','card','take2'] if mode=='mask' else ['card','back','ordinary','mask','card','take0']
    cfg=dict(d['before'],seed=str(d['job']['seed']),choices=choices,event_misc=d['event']['misc'],reward_rng=d['streams'])
    def setup(root,display):
        (root/'start').write_text(json.dumps(dict(cfg,display=display)));return ['-Dspire.r7.maskreward='+str(root)]
    with TemporaryDirectory() as t:
        root=Path(t);code=root/'MaskedReward.java';peer=root/'peer.py'
        java=replace((base/'MaskedReward.java').read_text(),'(AbstractRelic)Class.forName("com.megacrit.cardcrawl.relics."+row.get(0).getAsString()).newInstance()',
            'com.megacrit.cardcrawl.helpers.RelicLibrary.getRelic(row.get(0).getAsString()).makeCopy()')
        java=replace(java,'r.setCounter(row.get(1).getAsInt()-1)','r.setCounter(row.get(1).getAsInt())')
        # Bag of Preparation draws two extra at the beginning. Wait for the entire starting hand before replacing it.
        java=replace(java,'player.hand.size()>=5','player.hand.size()==7')
        code.write_text(java)
        peer.write_text((base/'peer.py').read_text().replace("elif label in ('card','bowl','gold','potion','key'):","elif label=='ordinary':\n                cmd='choose '+str(frame['options'].index('gold'))\n            elif label in ('card','bowl','gold','potion','key'):"))
        r=prior.run(d['job']['seed'],'bark-mask-'+mode,[code],peer,setup)
        r.update(input=files.sha(p),fixture=files.sha(code),controller=files.sha(peer))
    files.write(HERE/f'ORIGINAL_4303_{mode}.json',r);print(mode,r['event'],r['rows'][0]['options'],flush=True)
if __name__=='__main__':
    for m in sys.argv[1:]:run(m)
