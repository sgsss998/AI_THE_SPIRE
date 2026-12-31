"""Link a second standalone C++ planner to the published archive and audit all its physical moves."""
from importlib.util import module_from_spec,spec_from_file_location
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from pathlib import Path
import json,subprocess,gzip
from . import audit,build,compact
from .. import paired,retail_profile
HERE=Path(__file__).resolve().parent
def planner(folder):
    receipt=json.loads((folder/'BUILD.json').read_bytes())
    info=json.loads(build.profile.PINNED_BUILD.read_bytes())['modules']['_fixture_setup'];args=list(info['args'])
    point=args.index(str(build.PREFIX/'_fixture_setup.cpp'))
    with TemporaryDirectory() as tmp:
        name='_r7_linked_spire_edges';args[point]=str(HERE/'external.cpp');args[point+1]=str(folder/receipt['static_library'])
        args[-1]=str(Path(tmp)/info['file'].replace('_fixture_setup',name))
        out=subprocess.run(args,capture_output=True,text=True)
        if out.returncode:raise RuntimeError(out.stderr)
        spec=spec_from_file_location(name,args[-1]);module=module_from_spec(spec);spec.loader.exec_module(module);return module
def run(folder):
    folder=Path(folder);mod=planner(folder);candidate=compact.wrap(folder=folder);samples=[]
    for name in audit.NAMES:
        e,s,f,r=audit.baseline(name);cfg=r['conditions'];seed=cfg['seed']
        actual=SimpleNamespace(make_engine=lambda:candidate.make_engine(original_sources=[]),make_session=candidate.make_session)
        ee,ss,ff=paired.prepared(actual,seed,lambda k:paired.setup().prepare(k,cfg['heart'],cfg['hp'],cfg.get('pyramid',False)))
        ff=paired.sim.step(ss,ff,110);groups=[];widths=set()
        for row in r['rows']:
            delta=audit.difference(f.state.vector,ff.state.vector)
            if delta or (f.action_gaps,f.supported_actions,f.policy_mask,f.done)!=(ff.action_gaps,ff.supported_actions,ff.policy_mask,ff.done):
                raise AssertionError((name,row['index'],delta,f.page))
            widths.add((len(ff.state.vector),len(ff.supported_actions)))
            if row['command'] is None:break
            core=ee._source._env
            edges=mod.menu(core);seqs=audit.physical(ee,ff)
            hand=ee._raw.hand_order
            if hand.active and ee._raw.choice_metadata['selection']['multi_task']:
                selection=ee._raw.choice_metadata['selection']
                assert selection['pick_count']==1
                physical={tuple([i]) for i in hand.all}
                if selection['can_pick_zero']:physical.add(())
                emitted={tuple(indices) for kind,indices in edges if kind=='select-and-confirm'}
                assert len(edges)==len(emitted) and emitted==physical,(name,row['index'],edges,physical)
            else:
                physical={seq[0] for seq in seqs.values()}
                emitted={value for kind,value in edges if kind=='native'}
                assert len(edges)==len(emitted) and emitted==physical,(name,row['index'],edges,physical)
            groups.append(dict(at=row['index'],enumerated=len(edges),public_rights=len(seqs),full_policy_match=True))
            a=paired.action(row['command']);f=paired.sim.step(s,f,a);ff=paired.sim.step(ss,ff,a)
        samples.append(dict(case=name,widths=sorted(widths),states=len(r['rows']),groups=groups))
        print(name,len(groups),flush=True)
    receipt=json.loads((folder/'BUILD.json').read_bytes())
    d=dict(compact_signature=candidate.interface_signature().state_sha256,native_signature=receipt['signature'],samples=samples,
        static_library_sha256=json.loads((folder/'BUILD.json').read_bytes())['archive_sha256'])
    paired.campaign.write(HERE/('LINKED_OPENMP.json' if receipt['openmp'] else 'LINKED.json'),d)
if __name__=='__main__':
    import sys
    run(sys.argv[1])
