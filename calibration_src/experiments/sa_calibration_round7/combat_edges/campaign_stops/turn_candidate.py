from . import potion_candidate as bottle
from .skills import candidate as skills
from .enemy_turn import attach

make_engine=bottle.make_engine
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    p=skills.base
    owner=attach(skills.attach(p.attach_descendants(p.attach_choices(p.assemble(e)))))
    return skills.Session(p.Session(p.NativeRows(owner,e),e),e)
