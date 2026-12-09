import json
from . import evidence
from ..event_deck_selection import live

def run():
    p=evidence.HERE
    for seed in (991784430,991784431,991784432,991784433,991784434):
        observed=[]
        for vault in (False,True):
            def prepare(root,display):
                (root/'plan').write_text(json.dumps(dict(display=display,vault=vault)))
                return []
            r=live.run(seed,'timer-vault-'+str(seed)+'-'+str(vault),[p/'RetailTimerRoom.java'],p/'vault_peer.py',prepare)
            rows=r['rows']
            if len(rows)==1:break
            observed.append(r)
        if len(observed)<2:continue
        a,b=observed
        assert a['rows'][0]['enemies']==b['rows'][0]['enemies']
        found=[]
        for group in (a,b):
            first,end=group['rows']
            assert first['turn']==1 and end['turn']==2
            found.append([z[3] for z in end['enemies'] if z[1]=='Exploder'])
        assert found[0]!=found[1],found
        evidence.campaign.write(p/'VAULT.json',dict(seed=seed,regular=a,skipped=b,
            second_turn_countdowns=found,peer=evidence.campaign.sha(p/'vault_peer.py')))
        print(found,flush=True);return
    raise RuntimeError('None of the controlled ordinary encounters contained an Exploder')
if __name__=='__main__':run()
