"""Drink the saved, physical Dexterity Potion at the second boss, then test one combat turn."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .source import HERE,sim,campaign,current
from . import belt_edition,turn
def run():
    g=campaign.read(HERE/'DEX_AFTER_CULTIST.json')
    e,s,f=sim.at(belt_edition,g['seed'],g['actions'])
    assert f.state.vector[3]==51 and f.supported_actions[71]
    f=sim.step(s,f,71);line=[*g['actions'],71]
    campaign.write(HERE/'dex-at-twins.json',dict(seed=g['seed'],actions=line,end=current(e,f)))
    _local_dependencies(turn.run,edition=belt_edition)('dex-at-twins.json','dex-twins-first',1000000)
if __name__=='__main__':run()
