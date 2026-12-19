"""Replay both documented A20 heart victories using only public decisions from a fresh run."""
from hashlib import sha256
from pathlib import Path
from functools import lru_cache
import json
from ..replay_choices import RUNS,decision_history,normalize
from ...hand_casualties import candidate
from ...endgame_search.conserve import route
from ...endgame_search.tournament import read,write
from ...natural.opening_portfolio import CARD,RELIC
from ....episode import option_row,ROOM
HERE=Path(__file__).resolve().parent

def play(name):
    record,=RUNS.glob(f'*THE_SILENT/{name}.run')
    human=json.loads(record.read_text())
    assert human['floor_reached']==57 and human['ascension_level']==20 and human['victory']
    seed=int(human['seed_played'])%(2**64)
    base=decision_history(human);seen=[]
    def choose(f,legal):
        a=base(f,legal);v=f.state.vector
        physical=[(i,option_row(v,i)) for i in legal if i>=110]
        if f.page in ('NEOW_OFFERS','CARD_REWARD','BOSS_RELIC_PICKER','COMBAT_REWARD','SHOP_SCREEN') or v[6] in (1,5,7):
            seen.append(dict(floor=int(v[3]),page=f.page,screen=int(v[6]),current_hp=int(v[0]),chosen=a,offers=physical))
        return a
    out=route(seed,candidate,pick=choose,cap=2400)
    out.update(original_file=record.name,original_sha256=sha256(record.read_bytes()).hexdigest(),source_build=human['build_version'],
               original_final_floor=human['floor_reached'],original_seed=human['seed_played'],history_options=seen)
    write(HERE/f'{name}-baseline.json',out)
    print(name,out['peak'],out['reason'],out['end'],len(out['actions']),flush=True)
if __name__=='__main__':
    from sys import argv
    for n in argv[1:]:play(n)
