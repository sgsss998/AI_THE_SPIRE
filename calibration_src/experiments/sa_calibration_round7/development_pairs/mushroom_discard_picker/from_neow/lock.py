"""Check the original replay, each per-run receipt, and all source pins before publishing."""
import gzip
import json
from tempfile import TemporaryDirectory
from pathlib import Path
from .plan import HERE,source,edition
from .controls import seal_exchange


def run():
    c=source.campaign;bound=HERE/'bound_grid'
    srcs=HERE.parents[1]
    for folder,steps,name in ((HERE,59,'unbound_original_control'),(bound,315,'natural_terminal')):
        result=c.read(folder/'ELITE_NATURAL.json')
        assert result['simulation_prefix']==c.sha(folder/'PLAN.json')
        peer=srcs/'joint_reward_stops/elite_peer.py'
        driver=srcs/'joint_reward_stops/elite_live_driver.py' if folder==HERE else HERE/'driver.py'
        assert result['peer_sha256']==c.sha(peer) and result['controller_sha256']==c.sha(driver)
        assert result['matched_actions']==steps and result['status']==name
        assert len(result['files'])==4 and all(c.sha(folder/f)==h for f,h in result['files'].items())
    sig=edition.interface_signature().state_sha256
    assert c.read(bound/'AUDIT.json')['signature']==sig and c.read(bound/'MENU_CHECKED.json')['signature']==sig
    checked=c.read(bound/'FIELDS_CLASSIFIED.json');undo=c.read(bound/'MENU_UNDO.json')
    assert checked['source']==c.sha(bound/'ELITE_FIELDS.json') and checked['counted_differing_groups']==282
    assert undo['signature']==sig and undo['equal_after_targeted_branches']==299 and undo['map_return_only']==16
    assert undo['native_receipt']['fixture_sources']=={'SelectedDiscard.java':c.sha(HERE/'SelectedDiscard.java')}
    logs=[json.loads(line) for line in gzip.open(bound/'ELITE_NATURAL_ACTIONS.jsonl.gz','rt')]
    available=json.load(gzip.open(bound/'CONTROL_CANDIDATES.json.gz','rt'))
    assert len(logs)==len(available)==315
    assert result['terminal']==logs[-1]['after']
    assert [r['index'] for r in logs]==list(range(1,316))
    wires=[json.loads(line) for line in gzip.open(bound/'ELITE_NATURAL_wire.jsonl.gz','rt')]
    assert [r['command'] for r in wires if r['command'].split()[0] not in ('state','start','ready')]==[r['command'] for r in logs]
    assert len([r for r in wires if r['command'].startswith('start ')])==1
    with TemporaryDirectory() as tmp:
        exchange=Path(tmp)
        for i,(entry,scene) in enumerate(zip(available,logs,strict=True)):
            msg=dict(snapshot=scene['before'],legal=entry['legal'],commands=entry['commands'])
            (exchange/f'request-{i}').write_text(json.dumps(msg))
        copy=exchange/'menus.json.gz';seal_exchange(exchange,copy,logs)
        assert c.sha(copy)==c.sha(bound/'CONTROL_CANDIDATES.json.gz')
    files={str(f.relative_to(HERE)):c.sha(f) for f in sorted(HERE.rglob('*')) if f.is_file()
           and '__pycache__' not in f.parts and f!=HERE/'FILES.json'}
    inputs=[srcs/'joint_reward_stops/elite_live_driver.py',peer,srcs/'incense_elite_reward/original_fields.py',
            srcs/'angry_deaths/peer.py',srcs/'event_deck_selection/live.py']
    dependencies={str(f.relative_to(srcs)):c.sha(f) for f in inputs}
    c.write(HERE/'FILES.json',dict(edition=sig,seed=result['seed'],files=files,dependencies_development_pairs=dependencies,
                                   picker_files=c.sha(HERE.parent/'FILES.json'),reward_files=c.sha(HERE.parent/'reward/FILES.json')))
    print(len(files),c.sha(HERE/'FILES.json'),flush=True)


if __name__=='__main__':run()
