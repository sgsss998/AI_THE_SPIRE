from ...three_key_endgame import dream_edition as parent
from .session import wrap
public=wrap(parent)
make_engine,make_session=public.make_engine,public.make_session
checks,interface_signature=public.checks,public.interface_signature
