"""Choose upgrades while the original route has spare health and combine poison with retain."""
import json
import sys
from types import SimpleNamespace

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import arena,branches,combo
from .collector_purse import edition
from ...deep_state.natural.opening_portfolio import CARD
from ...episode import option_row


def chooser():
    fallback=combo.policy()
    preferred=('CATALYST','BURST','WRAITH_FORM','CATALYST','WRAITH_FORM','CATALYST','WRAITH_FORM','NOXIOUS_FUMES','CRIPPLING_CLOUD','BOUNCING_FLASK','CALCULATED_GAMBLE')
    def choose(f,legal):
        v=f.state.vector
        rows=[(a,option_row(v,a)) for a in legal if option_row(v,a)]
        deck=[CARD.get(v[i]) for i in range(706,898,2) if v[i]]
        grown=[CARD.get(v[i]) for i in range(706,898,2) if v[i] and v[i+1]]
        if v[6]==1 and branches.EVENT.get(v[9])=='UPGRADE_SHRINE' and 110 in legal:return 110
        if v[6]==7:
            if not v[12] and v[3]>=10:
                key=next((a for a,row in rows if row[:2]==(10,2)),None)
                if key is not None:return key
            if v[0]>=46 and (v[4]!=3 or v[0]>=53):
                smith=next((a for a,row in rows if row[:2]==(10,1)),None)
                if smith is not None:return smith
        if v[6]==4 and v[26]==3:
            for name in preferred:
                if name in grown:
                    grown.remove(name)
                    continue
                chosen=next((a for a,row in rows if row[0]==1 and CARD.get(row[1])==name and not row[2]),None)
                if chosen is not None:return chosen
        if v[6]==10:
            priority=(('ADRENALINE',3),('WRAITH_FORM',3),('BOUNCING_FLASK',2),('CATALYST',4),('BURST',2),('CRIPPLING_CLOUD',2),('BACKFLIP',1),('ACROBATICS',1),('PREPARED',1))
            for name,limit in priority:
                if deck.count(name)<limit:
                    chosen=next((a for a,row in rows if row[0]==1 and CARD.get(row[1])==name),None)
                    if chosen is not None:return chosen
        if f.page=='SHOP_SCREEN' and len(grown)>=2:
            for a,row in rows:
                if row[0]==1 and CARD.get(row[1])=='CATALYST' and deck.count('CATALYST')<4:return a
        return fallback(f,legal)
    return choose


def run(src,cut,label,*first):
    parent=json.loads((arena.HERE/src).read_bytes())
    prefix=parent['actions'][:int(cut)]+list(map(int,first))
    worker=SimpleNamespace(Search=arena.conserve.Search,chooser=chooser)
    bind(arena.run,edition=edition,conserve=worker)(parent['seed'],label,prefix)

if __name__=='__main__':run(*sys.argv[1:])
