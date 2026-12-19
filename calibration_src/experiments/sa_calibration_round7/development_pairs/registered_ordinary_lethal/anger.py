"""Prevent a genuinely dead Gremlin Nob from gaining Strength when a Skill is played."""
from . import causal
FAMILY=causal.horn.family
NOB=FAMILY.MONSTERS['GREMLIN_NOB']+1
def install(engine):
    src=engine._source
    if getattr(src,'_dead_nob_skill_hook',False):return engine
    parent=src.step;capture=src._capture;pending=None
    def step(action,*,frame_id):
        nonlocal pending
        with src._lock:
            pending=None
            raw=src._current
            if raw and raw.frame_id==frame_id and raw.raw_base[5:8]==(20,9,1):
                rows=FAMILY.r3.ordinary.rows(raw.raw_base)
                if any(r[0]==NOB and r[1]==0 and r[4] and not r[6] and r[FAMILY.STATUS['ENRAGE']]>0 for r in rows):
                    pending=causal.editor().dead_enrage(src._env)
            try:return parent(action,frame_id=frame_id)
            finally:pending=None
    def observed():
        nonlocal pending
        found,pending=pending,None
        if found:causal.editor().finish_skill(src._env,found)
        return capture()
    src.step=step;src._capture=observed;src._dead_nob_skill_hook=True
    return engine
def replay(copy,eid):
    found=causal.editor().dead_enrage(copy)
    if not copy.is_valid(eid) or not copy.step(eid):return False
    if found:causal.editor().finish_skill(copy,found)
    return True
