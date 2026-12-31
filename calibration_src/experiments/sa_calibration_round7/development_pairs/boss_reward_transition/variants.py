from tempfile import TemporaryDirectory
from ..death_causes import blast
from . import repro,conditions,session,edition
from ... import campaign
from ...shop_range.audit import REL

def run():
    j,inputs=repro.inputs();e,s,f=repro.replay(edition,j,inputs);env=e._source._env
    untouched=tuple(env.observe())
    native={r['case']:r for r in campaign.read(repro.HERE/'ORIGINAL.json')['cases']}
    rows=[]
    with TemporaryDirectory() as t:
        helper=blast.build(t,repro.HERE/'variants.cpp','_r7_boss_chest_variants')
        ids={name:i-1 for i,name in REL.items()}
        for name,keys,bank,extra,hp in conditions.CASES:
            clone=env.clone();helper.configure_copy(env,clone,keys,bank,hp,[ids[n] for n in extra])
            initial=tuple(clone.observe());flags=session.relic_switches().read(clone,clone.steps)
            assert tuple(env.observe())==untouched and clone.is_valid(81) and clone.step(81)
            after=tuple(clone.observe());post=session.relic_switches().read(clone,clone.steps)
            assert session.expected(initial,after,flags,post),(name,initial[:15],after[:15])
            other=native[name];bits=int(after[12])+2*int(after[13])+4*int(after[14])
            assert [int(after[0]),int(after[2]),bits]==[other['after_hp'],other['after_gold'],other['keys']]
            raw=[n for n in range(81,96) if clone.is_valid(n)]
            assert raw==[81,82,83,84]
            rows.append(dict(case=name,keys=bits,bank=bank,initial_assets=list(map(int,initial[:3])),settled_assets=list(map(int,after[:3])),
                             shelf=[(int(after[k]),int(after[k+1])) for k in (322,328,334,340)],legal=raw,
                             physical_flags_before=flags,physical_flags_after=post))
    campaign.write(repro.HERE/'VARIANTS.json',dict(route_seed=j['seed'],directed_clone_cases=rows))
    print('paired original and physical branches',len(rows))
if __name__=='__main__':run()
