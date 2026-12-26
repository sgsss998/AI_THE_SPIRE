from .. import natural
from . import edition
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
fight=_local_dependencies(natural.fight,edition=edition)
if __name__=='__main__':
    fight('camp-wraith_form-first.json','paused-first','awakened',77)
    g=natural.campaign.read(natural.HERE/'paused-first.json')
    if g['end']['floor']==51 and not g['end']['done']:fight('paused-first.json','paused-twins','twins',27)
