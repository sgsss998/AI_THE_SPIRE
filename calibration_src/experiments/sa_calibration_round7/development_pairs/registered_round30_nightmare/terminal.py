"""Verify the last original callback against its real card, both original combat branches and signed public replay."""
import gzip,json
from pathlib import Path
from tempfile import TemporaryDirectory
from ....sa_calibration_round7.native_evidence import source as native_rules
from ..registered_round22_sentries.session import build
from . import verify
HERE,files=verify.HERE,verify.files
def run():
    report_path=HERE/'originals/30.json.gz';report=verify.read(report_path)
    doc=files.read(HERE/'VERIFIED.json')
    assert files.sha(report_path)==doc['comparison']
    issue,=report['unbound_or_different'];last=report['rows'][-1]
    assert issue['kind']=='additional_native_cast_needs_binding' and issue['index']==last['index']==report['checked_original_inputs']==119
    assert last['public_action']==170 and last['command']=='end' and last['offered']==[170] and not last['after'] and not last['before']
    seq,=issue['callbacks']
    ledger=verify.original.native.archive(30);journal=ledger/'ACTIONS.jsonl';source=json.loads(journal.read_bytes().splitlines()[-1])
    assert files.sha(journal)==doc['source']
    low,high=[source[k]['raw']['capture_alignment']['native_record_sequence'] for k in ('before','after')]
    native=next((ledger/'native_oracle').rglob('*native_oracle.jsonl'))
    callbacks=[json.loads(l) for l in native.read_bytes().splitlines()]
    casts=[r for r in callbacks if low<r['seq']<=high and r['kind']=='native_card_invoked']
    hit,=casts;d=hit['data'];g=source['before']['raw']['game_state'];doubt=g['combat_state']['hand'][0]
    assert hit['seq']==seq and source['command']=='end' and source['legal']==[170] and d['source']=='AbstractPlayer.useCard'
    assert d['hand_position']['status']=='matched_by_object_identity' and (d['hand_position']['index'],d['hand_position']['index_base'])==(0,0)
    assert (d['card']['id'],d['card']['uuid'])==(doubt['id'],doubt['uuid']) and doubt['id']=='Doubt' and not doubt['is_playable'] and doubt['cost']==-2
    assert d['card']['dont_trigger_on_use'] and not d['card']['is_in_autoplay'] and d['target']['status']=='null_argument'
    assert d['energy_on_use_argument']==0 and d['turn']==g['combat_state']['turn'] and d['floor']==g['floor']
    ends=report['terminal_pairs'];assert len(ends)==1 and ends[0]['model']==ends[0]['native'] and not ends[0]['native']['won']
    with TemporaryDirectory() as tmp:control=build(tmp,HERE/'DoubtHealth.cpp','_r7_doubt_surviving_health')
    evidence=[]
    for delta in (0,8):
        path=HERE/f'ORIGINAL_doubt_{delta}.json.gz';actual=verify.read(path)
        assert actual['journal']==doc['source'] and actual['source']==doc['game']==native_rules.RETAIL and actual['prefix']==118 and actual['delta']==delta
        assert actual['source']==native_rules.rules()['original'] and actual['fixture_sources']['DoubtWatch.java']==files.sha(HERE/'DoubtWatch.java')
        stages=actual['rows'];start=stages[0];assert start['hp']==4+delta and start['block']==14 and start['turn']==5 and start['damage']==21
        assert start['hand'][0]==actual['before']['game_state']['combat_state']['hand'][0]['uuid']
        with_weak=next(i for i,s in enumerate(stages) if s['powers'].get('Weakened')==1)
        assert any(s['hp']<start['hp'] for s in stages[with_weak:]) and stages[with_weak]['hp']==start['hp']
        e=verify.compare.joint.edition.make_engine();s=verify.compare.joint.edition.make_session(e);f=s.reset(report['seed'])
        for row in report['rows'][:-1]:
            if row['public_action'] is not None:f=verify.step(s,f,row['public_action'])
        env=e._source._env;cards=verify.compare.single.cards(e)
        assert e._source._backend.CARD_IDS[cards[0][0][0]-1]=='Doubt' and f.state.vector[0]==4 and not control.weak(env)
        if delta:control.add_eight(env)
        out=verify.step(s,f,170);final=actual['after']['game_state']
        assert out.done==(delta==0) and out.state.vector[0]==final['current_hp']==(5 if delta else 0)
        if delta:
            assert final['combat_state']['turn']==int(out.state.vector[902])+1==6
            weak,=[p['amount'] for p in final['combat_state']['player']['powers'] if p['id']=='Weakened']
            assert control.weak(env)==weak==1
        else:
            assert not any(out.supported_actions) and final['screen_type']=='GAME_OVER'
        evidence.append(dict(extra_health=delta,rows=len(stages),first_weak=with_weak,hp_before=start['hp'],hp_after=final['current_hp'],
                             done=out.done,source=files.sha(path),weak_at_surviving_next_turn=1 if delta else None))
    files.write(HERE/'WHOLE_ORIGINAL.json',dict(signature=doc['signature'],seed=doc['seed'],comparison=files.sha(report_path),
       hand_branches=files.sha(HERE/'VERIFIED.json'),journal=doc['source'],callback_archive=files.sha(native),
       raw_findings=report['unbound_or_different'],explained=[dict(index=last['index'],callback=seq,card=doubt['uuid'],
       rule=native_rules.rules()['doubt_end_turn'],effect=native_rules.rules()['doubt_use'],controls=evidence)],unresolved=[],
       inputs=report['checked_original_inputs'],field_groups=report['field_group_checks'],terminal=ends[0]['native']))
    print('Verified 119 real decisions and the end-turn curse on both sides of lethal damage',flush=True)
if __name__=='__main__':run()
