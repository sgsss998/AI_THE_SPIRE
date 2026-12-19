"""Compare retained original action classes, amounts and targets with the published pending effect."""
from . import source,complete,session
POWER={'Weak Potion':3,'FearPotion':3,'LiquidBronze':3,'DuplicationPotion':1,'Strength Potion':2,'Regen Potion':5,'Ancient Potion':1}
EFFECT={'Block Potion':[('GainBlockAction',12)],'Swift Potion':[('DrawCardAction',3)],'Fire Potion':[('DamageAction',20)],
        'Energy Potion':[('GainEnergyAction',0)],'ColorlessPotion':[('DiscoveryAction',1)],'SkillPotion':[('DiscoveryAction',1)],
        'PowerPotion':[('DiscoveryAction',1)],'BlessingOfTheForge':[('ArmamentsAction',0)],'GamblersBrew':[('GamblingChipAction',-1)],
        'LiquidMemories':[('BetterDiscardPileToHandAction',0)],'SteroidPotion':[('ApplyPowerAction',5),('ApplyPowerAction',5)],
        'Explosive Potion':[('VFXAction',0),('WaitAction',0),('DamageAllEnemiesAction',0)]}
EFFECT.update({name:[('ApplyPowerAction',n)] for name,n in POWER.items()})

def run(folder):
    out=[]
    for p in sorted(folder.glob('PAIR_*.json')):
        rr=source.HERE/p.name.replace('PAIR','RETAIL');retail=source.files.read(rr);sim=source.files.read(p)
        from .release import corrected
        if corrected(rr.name,retail['rows'][0]['witness']):continue
        assert sim['signature']==complete.interface_signature().state_sha256 and sim['original']==source.files.sha(rr)
        for prev,after in zip(sim['rows'],sim['rows'][1:]):
            cmd=prev['command'].split()
            if cmd[:1]==['reject']:
                assert prev['original_queue']==after['original_queue'] and prev['model_queue']==after['model_queue'];continue
            if cmd[:1]!=['potion']:continue
            name=prev['visible_belt'][int(cmd[2])]
            if cmd[1]=='discard':
                assert prev['original_queue']==after['original_queue'] and prev['model_queue']==after['model_queue'];continue
            t=int(cmd[3]) if len(cmd)>3 and name in ('Weak Potion','FearPotion','Fire Potion') else -1
            original=prev['original_queue']+[[kind,n,t] for kind,n in EFFECT[name]]
            assert after['original_queue']==original,(p,cmd,original,after['original_queue'])
            wire=next(k for k,v in source.POTIONS.items() if v==name)
            desired=[wire*6+max(0,t+1)]+([wire*6+1] if name=='SteroidPotion' else [])
            assert after['model_queue']==prev['model_queue']+desired,(p,cmd,desired,after['model_queue'])
            out.append(dict(file=rr.name,source=source.files.sha(rr),input=' '.join(cmd),name=name,target=t,original=original[len(prev['original_queue']):],model=desired))
    assert len({z['name'] for z in out})==19
    source.files.write(folder/'QUEUES.json',out)
if __name__=='__main__':run(source.HERE/'replays'/complete.interface_signature().state_sha256)
