"""Mutate independently observed prize transitions and check the claim verifier rejects each one."""
import gzip
import json
from ..following_combat.capture import replay,step
from .original import HERE,CASES,OLD,campaign
from . import candidate,session

def run():
    rows=[]
    for i in (4461,8971,9923):
        case=campaign.files.read(CASES/'cases'/f'{i:04}.json')
        route=next((OLD/'cohort'/case['sig']).glob(f'*/routes/{i:04}.json.gz'))
        assert campaign.files.sha(route)==case['route']
        with gzip.open(route,'rt') as stream: prefix=json.load(stream)['row']['actions'][:case['step']]
        e,controller,frame=replay(candidate,case['job'],prefix)
        before=e._raw.raw_base
        item=int(before[323])
        after=step(controller,frame,110);physical=e._raw.raw_base
        assert session.acquired(before,physical,item)
        tests={}
        for name,offset in [('current_hp',0),('gold',2),('slots',16),('potion',17),
                            ('relic_count',23),('new_relic_counter',33+2*int(before[23]))]:
            value=list(physical);value[offset]+=1
            tests[name]=not session.acquired(before,tuple(value),item)
        other=next(x for x in session.COUNTERS if x!=item)
        tests['wrong_relic']=not session.acquired(before,physical,other)
        tests['reward_already_taken']=not after.supported_actions[110]
        try:step(controller,frame,110)
        except Exception as error:
            if type(error).__name__!='StaleFrameError':raise
            tests['reused_button']=True
        assert len(tests)==9 and all(tests.values()) and e._raw.raw_base==physical
        rows.append(dict(index=i,tests=tests))
    campaign.files.write(HERE/'NEGATIVE.json',dict(edition=candidate.interface_signature().state_sha256,rows=rows))

if __name__=='__main__':run()
