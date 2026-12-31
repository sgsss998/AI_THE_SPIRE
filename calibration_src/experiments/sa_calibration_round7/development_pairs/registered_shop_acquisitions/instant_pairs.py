"""Buy the three previously excluded relics through the public environment and compare retail outcomes."""
from . import instant,candidate,inspect
from ..registered_random12_boundaries.session import LEAVE
from ..registered_shop_frontiers.sales_audit import commands
from ..registered_shop_frontiers import source
from ..registered_boss_and_shop import edition as parent
import gzip
import json

def run():
    edition=candidate.wrap(parent)
    rows=[]
    for i in (7970,8735,4101):
        case=source.files.read(source.HERE/f'CASE_{i:04}.json')
        phys=source.files.read(instant.HERE/f'PHYSICAL_{i:04}.json')
        slot=phys['slot']
        native=json.load(gzip.open(instant.HERE/f'RETAIL_{i:04}_slot{slot}.json.gz'))
        old,new=native['rows'][1:3];before,after=phys['before'],phys['after']
        assert [a[:2] for a in old['deck']]==before['deck'] and [a[:2] for a in new['deck']]==after['deck']
        assert new['relics'][-1][1]+1==after['held'][-1][1]
        assert new['physical']['bank_active']==bool(after['bank']) and old['physical']['bank_active']==bool(before['bank'])
        e,ss,f=source.replay(edition,case['job'],[])
        acknowledgements=[]
        for move,aid in enumerate(case['prefix']):
            if f.page==LEAVE:
                assert (i,move)==(4101,65) and [k for k,v in enumerate(f.supported_actions) if v]==[110]
                env=e._source._env
                snapshot=inspect.read(env,e._source._backend)
                steps=f.engine_steps
                f=source.step(ss,f,110)
                assert f.engine_steps==steps and inspect.read(env,e._source._backend)==snapshot
                acknowledgements.append(dict(before_old_action=move,public=110,engine_step=steps))
            f=source.step(ss,f,aid)
        now=inspect.read(e._source._env,e._source._backend)
        for k in ('deck','held','stock','bank','base'):
            assert json.loads(json.dumps(now[k],default=lambda n:n.item()))==before[k],(i,k)
        commands(old)
        commands(new)
        aid=case['missing_physical_offers'][0]['public']
        assert aid not in case['after']['mask'] and f.supported_actions[aid],(i,aid,e._inner._commands)
        assert not f.action_gaps
        post=source.step(ss,f,aid)
        paid=e._courier_reward_process.record['instant_relic_purchases'][-1]
        assert post.state.vector[2]==new['gold']==paid['after_gold'] and paid['paid']==old['gold']-new['gold']
        assert instant.presentation(paid['before_words'],paid['audible'])[:2]==tuple(paid['after_words'])
        rows.append(dict(index=i,original=source.files.sha(instant.HERE/f'RETAIL_{i:04}_slot{slot}.json.gz'),
                         source=case['source_route'],additional_acknowledgements=acknowledgements,action=aid,payment=paid,post_gaps=list(post.action_gaps)))
        print(i,aid,paid,flush=True)
    source.files.write(instant.HERE/'INSTANT_PAIRS.json',dict(signature=edition.interface_signature().state_sha256,rows=rows))

if __name__=='__main__':run()
