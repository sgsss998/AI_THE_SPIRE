from . import original,edition
from ..incense_elite_reward import original as parent
from ...background_native.offscreen_probe import RETAIL
def run():
    c=original.campaign;h=original.HERE;sig=edition.interface_signature().state_sha256
    p=c.read(h/'PAIRED.json');n=c.read(h/'NEGATIVE.json');a=c.read(h/'NATURAL_ORIGINAL_59.json');natural=c.read(h/'NATURAL.json')
    assert len(p['choices'])==6 and p['frames']==32 and p['commands']==26 and p['retail_sha']==RETAIL
    assert len(n['rejected_commands'])==6 and len(n['rejected_corrupt_states'])==5 and natural['repeat']['matched']
    assert all(o['signature']==sig for o in (p,n,a,natural))
    assert a['full_original']==c.sha(parent.HERE/'ELITE_NATURAL.json')
    docs={p.name:c.sha(p) for p in sorted(h.iterdir()) if p.is_file() and p.name!='FILES.json'}
    c.write(h/'FILES.json',dict(files=docs,signature=sig,geometry=[3652,224],original_source=c.sha(original.SOURCE),original_natural=a['full_original']))
    print(len(docs),c.sha(h/'FILES.json'),sig)
if __name__=='__main__':run()
