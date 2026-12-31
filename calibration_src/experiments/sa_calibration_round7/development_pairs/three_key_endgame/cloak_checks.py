"""Repeat the 46 original controls and independently check all observable action menus, piles, enemies and powers."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .source import HERE,campaign
from . import compare,terminal,dream_edition
FILES={'twin-first.json':'cloak-twins.json','TWINS_POSITION.json':'CLOAK_TWINS_POSITION.json','TWINS_RETAIL.json.gz':'CLOAK_TWINS_RETAIL.json.gz','TWINS_COMPARE.json':'CLOAK_TWINS_CHECKS.json'}
class Evidence:
    parents=HERE.parents
    def __init__(self,files):self.files=files
    def __truediv__(self,key):return HERE/self.files.get(key,key)
def physical_powers(items,v,base,kind):
    result=compare.powers(items,v,base,kind)
    if kind!='player':return result
    native=result['original'];model=result['model']
    if 'wraithformv2' in native:native['wraithform']=-native.pop('wraithformv2')
    if 'intangibleplayer' in native:native['intangible']=native.pop('intangibleplayer')
    if v[1740]:model['retaincards']=int(v[1740])
    predicted=[]
    from ...deep_state.historical_routes.current.first import CARD
    normalize=lambda name:''.join(c for c in name.lower() if c.isalnum())
    for slot in range(4):
        idx=1741+3*slot;card,up,copies=map(int,v[idx:idx+3])
        if card:predicted.append([normalize(CARD[card]),up,copies,int(v[3648+slot])])
    observed=[[normalize(p['card']['id']),p['card']['upgrades'],p['amount'],p['card'].get('misc',0)] for p in items if p['id']=='Night Terror']
    native.pop('nightterror',None)
    if observed:native['pending_nightmare']=observed
    if predicted:model['pending_nightmare']=predicted
    result['matched']=native==model
    return result
def run(route='cloak-twins.json',label='CLOAK_TWINS'):
    files={k:v.replace('CLOAK_TWINS',label) for k,v in FILES.items()}
    files['twin-first.json']=route
    def frozen(src):return campaign.read(HERE/files.get(src.name,src.name))
    stored=SimpleNamespace(read=frozen,sha=campaign.sha,write=campaign.write)
    e=terminal.wrap(dream_edition)
    _local_dependencies(compare.run,HERE=Evidence(files),campaign=stored,edition=e,powers=physical_powers)()
if __name__=='__main__':
    import sys
    run(*sys.argv[1:])
