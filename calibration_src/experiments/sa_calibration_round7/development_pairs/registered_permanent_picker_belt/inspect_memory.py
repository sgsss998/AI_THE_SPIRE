from . import source
from ..liquid_memory_belt.session import kernel
from ..registered_hand_bottle_rules.bark import souls
import sys
if __name__=='__main__':
    ids=set(map(int,sys.argv[1:]));
    for path in sorted(source.HERE.glob('CASE_*.json')):
        c=source.files.read(path)
        if c['actual_page']!='LIQUID_MEMORIES_DISCARD' or ids and c['index'] not in ids:continue
        e,s,f=source.old.hand.replay(source.parent,c['job'],c['prefix']);v=f.state.vector;print(c['index'],e._current.page,e._current.action_gaps,f.action_gaps, bool(e._single_memory),kernel().pending_counts(e._source._env,f.engine_steps),souls.decode(v),getattr(e,'_pending_single_souls',None),flush=True)
