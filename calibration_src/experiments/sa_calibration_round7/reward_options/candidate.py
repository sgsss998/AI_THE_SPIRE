from . import survey,projection
make_engine=survey.old.make_engine
def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    s=survey.old.make_session(engine);orig=s._project
    def publish(f):return projection.project(orig(f),engine)
    s._project=publish
    return s
