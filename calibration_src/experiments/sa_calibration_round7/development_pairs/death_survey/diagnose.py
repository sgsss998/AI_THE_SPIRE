from . import survey,discard as d
from ..following_combat.capture import replay,step
from ..following_combat.session import decision_pages
import sys

def run(i):
    c=survey.campaign.read(survey.HERE/'cases'/f'{i}.json');j=c['job'];cfg=j['process_rng'];e=survey.v76.make_engine(process_words=cfg['initial_words'],purchase_sound=cfg['shop_pitch']);s=survey.v76.make_session(e);p=decision_pages(s);f=s.reset(j['seed'])
    for a in c['prefix'][:-1]:f=step(s,f,a)
    src=p._source;prior=p._current;cards=d.horn.cards(e);words=d.horn_shuffle.stream(e._source._env);a=c['prefix'][-1];prev=p._publish
    def inspect(f):
        res=prev(f);raw=e._raw;w=d.battle.r3.ordinary.observer().inspect(e._source._env)
        print(i,'menu',d.menu(f,raw,e._source._env),'actor',d.actor_rows(f,w),'start',d.start(e,src,f,raw,cards,d.horn.cards(e),a,words,d.horn_shuffle.stream(e._source._env)),'prev_support',prior.supported_actions[a],'bind',d.battle.checked_bindings(f,raw,e._source._env,{0},True),dict(raw.choice_metadata['choices'][0]['source_ref']),'sel',dict(raw.choice_metadata['selection']),'ord',raw.hand_order.all,'raw powers',f.state.vector[1253:1259],'w',[(k,w[k])for k in ('in_battle','undecided','over','turn_ended','end_queued','alive','physical_order')],flush=True)
        return res
    p._publish=inspect;step(s,f,a)
for i in sys.argv[1:]:run(int(i))
