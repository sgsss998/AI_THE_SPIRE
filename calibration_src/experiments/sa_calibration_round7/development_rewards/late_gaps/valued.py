from . import late_build as base,value_receipts
def make_engine():return value_receipts.install(base.make_engine())
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    s=base.make_session(e);old=s.project;s.project=lambda f:value_receipts.project(old(f),e)
    return s
