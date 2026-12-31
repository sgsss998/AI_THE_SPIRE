import sys,json
from . import arena,smith,energy
from .collector_purse import edition
from ...episode import option_row
from ...deep_state.natural.opening_portfolio import CARD
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from types import SimpleNamespace

def policy():
    base=smith.policy()
    def choose(f,legal):
        v=f.state.vector;names=[CARD.get(v[j]) for j in range(706,898,2) if v[j]];ups=[CARD.get(v[j]) for j in range(706,898,2) if v[j] and v[j+1]]
        if v[6]==10 and v[4]>=2:
            rows=[(CARD[r[1]],a) for a in legal if (r:=option_row(v,a)) and r[0]==1]
            for name,limit in [('ADRENALINE',3),('CATALYST',3),('WRAITH_FORM',3),('BURST',2),('PREPARED',1),('ACROBATICS',1)]:
                if names.count(name)<limit:
                    for cid,aid in rows:
                        if cid==name:return aid
        if v[4]==3 and v[6]==7 and v[0]>=.52*v[1]:
            for a in legal:
                r=option_row(v,a)
                if r and r[:2]==(10,1):return a
        if f.page=='PERMANENT_CARD_GRID' and v[26]==3:
            rows=[(CARD[r[1]],a) for a in legal if (r:=option_row(v,a)) and r[0]==1]
            for name,num in [('CATALYST',1),('WRAITH_FORM',1),('CATALYST',2),('WRAITH_FORM',2),('BURST',1)]:
                if ups.count(name)<num:
                    for cid,aid in rows:
                        if cid==name:return aid
        return base(f,legal)
    return choose
def run(seed,label,source,cut,*tail):
    q=json.loads((arena.HERE/source).read_bytes());prefix=q['actions'][:int(cut)]+list(map(int,tail))
    follow=bind(arena.run,edition=edition,conserve=SimpleNamespace(Search=arena.conserve.Search,chooser=policy))
    follow(int(seed),label,prefix)
if __name__=='__main__':run(*sys.argv[1:])
