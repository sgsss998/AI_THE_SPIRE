from ....deep_state.gremlin_leader.original import execute
from .. import source
from .position import HERE
def run():
    out=execute(HERE/'RetailParentMoves.java','RetailParentMoves',('monsters.exordium.SpikeSlime_L','cards.DamageInfo'))
    rows=[r.split('\t')[1:] for r in out.splitlines() if r.startswith('MOVE\t')]
    assert len(rows)==100 and all(int(x[0])==n and (int(x[1]),x[2])==((1,'ATTACK_DEBUFF') if n<30 else (4,'DEBUFF')) for n,x in enumerate(rows))
    source.campaign.write(HERE/'PARENT_MOVES.json',dict(method='SpikeSlime_L.getMove after SPLIT',hist=[3],ascension=20,
        fixture=source.campaign.sha(HERE/'RetailParentMoves.java'),rolls=rows))
    print(len(rows),flush=True)
if __name__=='__main__':run()
