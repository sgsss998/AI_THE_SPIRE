"""Branch over every physical card, both key orders and the health option from the natural run."""
from . import edition, survey
from ...event_results.session import deck
from ...late_shops.courier.training import campaign as runner
from ...deep_events.v70_encounters.verify import fork_each
import json

def run():
    old=survey.campaign.read(survey.HERE/'976.json')
    job=old['job']
    target=job['process_rng']; e=edition.make_engine(process_words=target['initial_words'],purchase_sound=target['shop_pitch'])
    s=edition.make_session(e); f=s.reset(job['seed'])
    for a in old['actions']:f=survey.step(s,f,a)
    def options(frame,kind):
        return [a for a in survey.legal(frame) if 110<=a<170 and frame.state.vector[322+6*(a-110)]==kind]
    def branch(route):
        frame=f; base=f.state.vector
        orig=deck(base)
        path=[]
        for op in route:
            assert not frame.action_gaps and frame.policy_mask==frame.supported_actions
            if op=='open':aid,=options(frame,15)
            elif op=='return':aid=177
            elif op=='relic':aid,=options(frame,2)
            elif op=='key':aid,=options(frame,5)
            elif op=='hp':aid,=options(frame,14)
            elif op=='leave':aid=171
            else:aid=options(frame,1)[int(op)]
            frame=survey.step(s,frame,aid)
            path.append(dict(action=aid,op=op,page=frame.page,hp=frame.state.vector[:3],key=frame.state.vector[13],controls=survey.legal(frame)))
        v=frame.state.vector
        assert v[6]==5 and v[2]==272 and v[13]==int('key' in route)
        gain=2*('hp' in route)
        assert v[:2]==(1+gain,72+gain)
        expected=orig
        for i,wire in zip('012',(317,305,64)):
            if i in route:expected+=((wire,0),)
        assert deck(v)==expected
        return path
    paths=[['open','return','relic','open','return','key','open','hp','leave'],['key','relic','open','hp','leave'],
           ['relic','open','hp','key','leave'],['relic','leave']]
    for index in '012':
        paths.extend([['open',index,'relic','leave'],['relic','open',index,'key','leave']])
    results=fork_each(paths,branch)
    _,encoded=runner.worker(job,edition.__name__,2000)
    output=json.loads(encoded)
    survey.campaign.write(survey.HERE/'ELITE_BRANCHES.json',dict(job=job,old_step_error=old['cause'],signature=edition.interface_signature().state_sha256,
                          initial_actions=len(old['actions']),routes=results,continued={k:output[k] for k in ('reason','cause','engine_floor','actions','first_issue','trace_sha256','determinism')}))
    print(len(results),output['reason'],output['engine_floor'],len(output['actions']),flush=True)
if __name__=='__main__':run()
