"""Settle a real Act I/II boss purse worth no gold while Ectoplasm is equipped."""
from experiments.reward_ui_adapter.adapter import require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...development_rewards.encounters import session as room
from ...development_rewards.late_gaps import box_ecto,box_boss

class Boss(room.Boss):
    def __init__(self,provider,core):
        box_ecto.Blocked.__init__(self,provider,core)
        v=self.p.base;names=provider.backend._backend.CARD_IDS;rares=set(room.load_pools()[0]['rare'])
        amounts={int((100+n)*.75+.5) for n in range(-5,6)}
        if room.IDOL in dict(room.game.relics(v)):amounts={int(1.25*x+.5) for x in amounts}
        gold,=(r[1] for r in self.rows if r[0]==4)
        require(gold in amounts and all(names[int(r[1])-1] in rares for r in self.rows if r[0]==1),'Unexpected boss purse or card rarity')
    def step(self,aid,*,token):
        if self.choices.get(aid,(None,))[0]=='gold':return room.Room.step(self,aid,token=token)
        return super().step(aid,token=token)

install=_local_dependencies(box_boss.install,Boss=Boss)
project=_local_dependencies(room.menus.project,SOURCES=room.menus.SOURCES+(Boss,))
