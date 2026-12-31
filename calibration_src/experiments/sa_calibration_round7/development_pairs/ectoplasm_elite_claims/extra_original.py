"""Record exact belt permissions and sapphire-key bits in both reward orders, including all three card choices."""
import json
from .original import config, elite_fixture, chest_fixture, live
from . import source
PLANS={
    'cash_key_settled':(5783,['gold','sapphire_key']),
    'belt_cash':(5783,['relic','gold']),
    'bowl_second':(5965,['relic','card','@1']),
    'bowl_third':(5965,['relic','card','@2']),
    'egg_second':(7039,['relic','card','@1']),
    'egg_third':(7039,['relic','card','@2']),
}

def run(name):
    ix,actions=PLANS[name];job,cfg=config(ix)
    dest=source.HERE/f'ORIGINAL_{name}.json'
    if dest.exists():
        assert source.campaign.read(dest)['plan']==actions
        return
    chest=ix==5783
    src=chest_fixture.HERE/'RelicOffer.java' if chest else elite_fixture.HERE/'FixtureInventory.java'
    prop='relicOffer' if chest else 'inventory'
    def prepare(root,display):
        (root/'start').write_text(json.dumps(cfg))
        (root/'plan').write_text(json.dumps(dict(display=display,choices=actions,floor=cfg['stats'][3])))
        return ['-Dspire.r7.'+prop+'='+str(root/'start')]
    peer=source.HERE/('settled_key_peer.py' if name=='cash_key_settled' else 'peer.py')
    receipt=live.run(job['seed'],'full-claim-'+name,[src],peer,prepare)
    assert len(receipt['rows'])==len(actions)+1 and all('belt_permissions' in r for r in receipt['rows'])
    receipt.update(job=job,initial=cfg,plan=actions,peer_sha256=source.campaign.sha(peer))
    source.campaign.write(dest,receipt)
    print(name,len(receipt['rows']),flush=True)
if __name__=='__main__':
    for name in PLANS:run(name)
