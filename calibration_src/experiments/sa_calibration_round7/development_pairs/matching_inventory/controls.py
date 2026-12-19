"""Independent one-variable original controls for a missed pair, Frozen Egg, actual HP/gold and a consumed Omamori charge."""
from pathlib import Path
import json
from . import retail,positions
from ... import campaign
from ..discovery_mechanics import live

def one(label,held,mode,wanted):
    d=positions.HERE;src=d/'CASE_3865.json';case=campaign.read(src)
    cfg={k:case[k] for k in ('seed','hp','floor','keys','card_rng','deck')}
    cfg.update(held=held,potions=[None,None])
    out=d/f'CONTROL_{label}.json'
    if out.exists():return campaign.read(out)
    def prepare(root,display):
        filename=root/'config';filename.write_text(json.dumps(cfg))
        plan=dict(display=display,floor=case['floor'],drop=None,mode=mode,wanted=wanted)
        (root/'plan').write_text(json.dumps(plan))
        return [f'-Dspire.r7.matchPosition={filename}',f'-Dspire.r7.encounter={filename}']
    result=live.run(case['seed'],'retained-match-control-'+label,[d/'RetainedBoard.java',d/'BoardObjects.java'],d/'contrast_peer.py',prepare)
    rows=result['rows'];pre,post=rows[0],rows[-1];clicks=[row['clicked'] for row in rows if 'clicked' in row];layout=rows[2]['board']
    got=post['deck'][len(pre['deck']):]
    assert pre['deck']==cfg['deck'] and post['deck'][:len(pre['deck'])]==pre['deck']
    hp=[b-a for a,b in zip(pre['hp'],post['hp'],strict=True)]
    before=pre['relic_counters'];after=post['relic_counters']
    if mode=='upgrade':
        assert got==[[wanted,1]] and layout['upgrades'][clicks[0]]==layout['upgrades'][clicks[1]]==1 and hp==[0,0,0] and before==after
    elif mode=='resource':
        assert got==[[wanted,0]] and hp==[6,6,9] and before==after
    elif mode=='blocked':
        assert not got and hp==[0,0,0] and before==[['Darkstone Periapt',-1],['CeramicFish',-1],['Omamori',1]]
        assert after==[['Darkstone Periapt',-1],['CeramicFish',-1],['Omamori',0]]
    elif mode=='miss':assert not got and hp==[0,0,0] and before==after and layout['actual'][clicks[0]]!=layout['actual'][clicks[1]]
    result.update(mode=mode,controlled_from=campaign.sha(src),changed_assets=held,clicked=clicks,obtained=got,
                  stats_difference=hp,counters_before=before,counters_after=after,peer_sha256=campaign.sha(d/'contrast_peer.py'))
    campaign.write(out,result);print(label,got,hp,before,after,flush=True)
    return result
if __name__=='__main__':
    for label,held,mode,card in [
        ('unmatched',[['SnakeRing',0]],'miss',None),
        ('frozen-power',[['FrozenEgg2',0]],'upgrade','Tools of the Trade'),
        ('curse-resources',[['DarkstonePeriapt',0],['CeramicFish',0]],'resource','Injury'),
        ('curse-blocked',[['DarkstonePeriapt',0],['CeramicFish',0],['Omamori',2]],'blocked','Injury')]:
        one(label,held,mode,card)
