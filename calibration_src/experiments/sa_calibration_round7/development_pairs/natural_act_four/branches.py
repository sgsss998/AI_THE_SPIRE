"""Prioritize every offered key and keep bought supplies when a chest can be left closed."""
import json,sys
from types import SimpleNamespace
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import arena
from ...episode import option_row
from ...deep_state.endgame_search import early_keys
from ...deep_state.natural.opening_portfolio import CARD
from silent_env.observation import schema
EVENT={v+1:k for k,v in schema()['enums']['Event'].items()}

def selector():
    base=arena.conserve.chooser()
    def handle(f,legal):
        v=f.state.vector
        if v[6]==2:
            for a in legal:
                row=option_row(v,a)
                if row and row[0]==5 and row[1]==2 and not v[14]:return a
                if row and row[0]==5 and row[1]==1 and not v[13]:return a
        if v[6]==6 and v[14] and 171 in legal:return 171
        if v[6]==1 and EVENT.get(v[9]) in ('THE_LIBRARY','UPGRADE_SHRINE','TRANSMORGRIFIER','PURIFIER') and 111 in legal:return 111
        seek=early_keys.choose(f,legal)
        return seek if seek is not None else base(f,legal)
    return handle

if __name__=='__main__':
    seed,label,source,step=sys.argv[1:5];path=arena.HERE/source
    prefix=json.loads(path.read_bytes())['actions'][:int(step)]
    if len(sys.argv)>5:prefix.append(int(sys.argv[5]))
    run=bind(arena.run,conserve=SimpleNamespace(Search=arena.conserve.Search,chooser=selector))
    run(int(seed),label,prefix)
