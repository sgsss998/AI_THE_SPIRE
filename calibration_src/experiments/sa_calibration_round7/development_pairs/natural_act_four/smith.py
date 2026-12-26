"""Use a third-act fire to upgrade a specific physical card while the character can survive the next room."""
import json,sys
from types import SimpleNamespace
from . import arena,energy
from .collector_purse import edition
from ...episode import option_row,CARD,ROOM
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind

def policy():
    base=energy.policy()
    def pick(f,legal):
        v=f.state.vector
        if f.page=='KNOWING_SKULL_ASK' and 113 in legal:return 113
        if v[6]==7 and v[4]==3 and v[0]>=.62*v[1]:
            smith=next((a for a in legal if (r:=option_row(v,a)) and r[:2]==(10,1)),None)
            if smith is not None:return smith
        if v[6]==4 and v[26]==3 and f.page in ('PERMANENT_CARD_GRID','CAMPFIRE_SMITH_GRID'):
            rows=[(CARD[r[1]],a) for a in legal if (r:=option_row(v,a)) and r[0]==1 and r[2]==0]
            grown=[CARD.get(v[k]) for k in range(706,898,2) if v[k] and v[k+1]]
            preference=('CATALYST','WRAITH_FORM','BURST','WRAITH_FORM','CATALYST','ADRENALINE','BOUNCING_FLASK','LEG_SWEEP')
            for name in preference:
                if name in grown:grown.remove(name);continue
                if any(n==name for n,a in rows):return next(a for n,a in rows if n==name)
        if f.page=='PERMANENT_CARD_PREVIEW' and 172 in legal:return 172
        return base(f,legal)
    return pick
def run(seed,label,source,cut,*more):
    q=json.loads((arena.HERE/source).read_bytes());prefix=q['actions'][:int(cut)]+list(map(int,more))
    follow=bind(arena.run,edition=edition,conserve=SimpleNamespace(Search=arena.conserve.Search,chooser=policy))
    follow(int(seed),label,prefix)
if __name__=='__main__':run(*sys.argv[1:])
