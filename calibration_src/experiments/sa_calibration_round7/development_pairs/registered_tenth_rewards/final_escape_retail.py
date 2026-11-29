"""Reproduce the registered survivor's 13 HP / six block / one poison immediately before its escape."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import retail

def source():
    text=retail.source()
    return retail.replace(text,'m.currentBlock=0;','''m.currentBlock=slot==0?6:0;
                m.maxHealth=slot==0?47:54;
                m.addPower(new com.megacrit.cardcrawl.powers.StrengthPower(m,1));
                if(slot==0)m.addPower(new com.megacrit.cardcrawl.powers.PoisonPower(m,p,1));''')

def peer():
    return retail.replace(retail.peer(), "enemies=[[m['id'],m['current_hp'],m['intent']] for m in enemies]",
        "enemies=[[m['id'],m['current_hp'],m['max_hp'],m['block'],m['intent'],[(p['id'],p['amount']) for p in m['powers']]] for m in enemies]")
def run():
    tested=bind(retail.run,source=source,peer=peer,BRANCHES={'poisoned':(1,None,['returned','ordinary','leave'])})
    tested('poisoned')
if __name__=='__main__':run()
