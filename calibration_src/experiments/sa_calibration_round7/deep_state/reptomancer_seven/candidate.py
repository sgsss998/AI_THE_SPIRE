from ..darkling_blast import candidate as base
from ...hidden_enemy_moves import Session as Moves
from ...double_split.session import attach as seven
from .session import attach
make_engine=base.make_engine
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return attach(seven(Moves(base.make_session(e),e),e),e,3173)
