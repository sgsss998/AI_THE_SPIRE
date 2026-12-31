"""Drive one isolated A20 seed-1 wallet fixture through the archived small slime encounter."""
from dataclasses import asdict
from pathlib import Path
from uuid import UUID
import os
import json
import signal
import subprocess
import sys
import time
import traceback

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
ID='compact_fixture_slime_death_001'
DEST=ROOT/'native_runtime'/ID
sys.path.insert(0,str(ROOT/'scripts'))
from native_runtime import now,sha,verify,write
from native_pilot import append,bind,libraries,read
from experiments.action193_native import stage as wire
from experiments.combat_entry_settlement import fixture as wallet

ARCHIVE=ROOT/'native_runtime/compact_native_004/pilot/commands.jsonl'
ROUTE_PIN='7b5257f5d9dbe128bfe1e19a0d3745e626f58351aa7e110c1495afd2baa1b4fe'
ACTION_VERSION='communicationmod-193-v1'


def stage():
    """Reuse the already-compiled wallet fixture. The sole initial-condition change is 99→37 gold."""
    assert not DEST.exists()
    assert sha(ARCHIVE)==ROUTE_PIN
    wallet.ID=ID
    wallet.stage()
    target=DEST/'target.json'
    manifest=verify(DEST)
    assert manifest['fixture_mode'] is True and not (DEST/'process.json').exists()
    original=target.read_bytes()
    changes={rel:wire.rendered(rel) for rel in wire.PINNED}
    changes['src/core/grid193.py']=(wire.HERE/'grid.py').read_bytes()
    for rel,content in changes.items():
        f=DEST/'transport_snapshot'/rel
        if rel in wire.PINNED:
            assert sha(f)==wire.PINNED[rel]
        else:
            assert not f.exists()
        f.write_bytes(content)
        manifest['files'][str(f.relative_to(DEST))]=dict(source='experiments/action193_native/stage.py',
              legacy_sha256=wire.PINNED.get(rel),sha256=sha(f))
    (DEST/'a193_source_before.json').write_bytes(original)
    manifest['native_action_version']=ACTION_VERSION
    write(target,manifest)
    assert verify(DEST)['native_action_version']==ACTION_VERSION


def route():
    assert sha(ARCHIVE)==ROUTE_PIN
    rows=[json.loads(l) for l in ARCHIVE.read_bytes().splitlines()]
    assert [r['index'] for r in rows]==list(range(len(rows)))
    assert rows[55]['command']=='play 1 0' and rows[57]['command']=='play 3 0' and rows[58]['command']=='play 3 1'
    return rows


def public(raw):
    g=raw['game_state']
    c=g.get('combat_state') or {}
    out={k:g.get(k) for k in ('seed','ascension_level','class','act','floor','current_hp','max_hp','screen_type','room_type','choice_list')}
    out.update(turn=c.get('turn'),player=c.get('player'),hand=[(x['id'],x['upgrades'],x['cost'],x['is_playable']) for x in c.get('hand',[])],
               monsters=[(m['id'],m['current_hp'],m['max_hp'],m['block'],m['half_dead'],m['is_gone'],
                          [(x['id'],x['amount']) for x in m['powers']]) for m in c.get('monsters',[])])
    return out


def check_point(snapshot,old,ordinal):
    current=public(snapshot.raw);expected=public(old['snapshot']['raw'])
    diff={k:(v,expected[k]) for k,v in current.items() if v!=expected[k]}
    # Room-entry intent animation may differ. No route decision uses the animation time.
    if diff:raise RuntimeError('Historical guard at '+str(ordinal)+': '+repr(diff))
    delta=snapshot.raw['game_state']['gold']-old['snapshot']['raw']['game_state']['gold']
    assert delta==-62 or ordinal==0 and delta==0, (ordinal,delta)


def read_new(stream):
    while True:
        pos=stream.tell();line=stream.readline()
        if not line.endswith(b'\n'):
            stream.seek(pos)
            return
        yield json.loads(line)


def now_pair():return dict(monotonic_ns=time.monotonic_ns(),utc=now())


def drive():
    from experiments.runtime_death_boundary.session import NativeGate,native_phase,WAIT,CLEAR,UnverifiedSemanticsError
    import fcntl
    terr=DEST/'fixture_control'
    terr.mkdir()
    rows=route()
    L,A,legal,load,*_=libraries(DEST)
    t,session,log,_=bind(DEST,L)
    gate=NativeGate.from_logs(t,log)
    res=read(DEST/'fixture_reservation.json')
    before=t.read_current()
    assert before is not None and before.raw['in_game'] is False and 'start' in before.raw['available_commands']
    write(terr/'header.json',dict(sample_kind='fixture',native_action_version=ACTION_VERSION,seed=1,training_eligible=False,
         reservation_id=res['reservation_id'],fixture_wallet=37,route_sha256=ROUTE_PIN,bridge_session=t.session,
         native_session=log.parent.name,launch_id=res['launch_id'],driver_sha256=sha(Path(__file__))))
    start=t.start('THE_SILENT',20,seed='1',timeout=40)
    write(terr/'start_result.json',start.as_dict())
    if start.status!='observed_start':raise RuntimeError('Start unresolved; no retry')
    until=time.monotonic()+25
    while time.monotonic()<until:
        receipt=read(DEST/'fixture_receipt.json')
        if receipt['status']=='loaded_and_disabled':break
        if receipt['status']!='armed':raise RuntimeError('Wallet fixture failed')
        time.sleep(.03)
    assert receipt['initializations']==1 and receipt['starting_wallet']==99 and receipt['configured_wallet']==37
    budget=ROOT/'reports/NATIVE_FIXTURE_BUDGET.json'
    with (budget.parent/'.native_budget.lock').open('a') as lk:
        fcntl.flock(lk,fcntl.LOCK_EX)
        ledger=read(budget)
        entry,=(r for r in ledger['reservations'] if r['reservation_id']==res['reservation_id'])
        entry.update(actual_initialization_observed=True,initialization_count=1,observed_utc=now(),purpose='death boundary with known 37-gold seed-1 treatment')
        tmp=budget.with_suffix('.tmp');write(tmp,ledger);tmp.replace(budget)
    for n in range(1,58):
        before=t.read_current()
        check_point(before,rows[n-1],n-1)
        action=rows[n]['action_id']
        assert action in legal(before.raw) and A.from_id(action).to_command()==rows[n]['command']
        if n==57:
            g=before.raw['game_state']['combat_state'];ms=g['monsters']
            assert g['hand'][2]['id']=='Strike_G' and ms[0]['current_hp']==4 and ms[0]['powers'][0]['id']=='Weakened'
            assert ms[1]['id']=='SpikeSlime_M' and ms[1]['current_hp']==30
        reply=t.step(action,expected_snapshot=before,timeout=25)
        if reply.status!='observed_transition' or reply.command!=rows[n]['command'] or reply.after is None:
            raise RuntimeError(f'Gameplay {n} unresolved; no retry: '+str(reply.status))
        if n==57:
            # Bind both active journals and try the live action on the newly issued frame immediately.
            death=gate.observe()
            attempt=now_pair()
            if death.phase!=WAIT:
                write(terr/'outcome.json',dict(status='wait_not_observed',actual=asdict(death),attempt=attempt))
                return
            try:gate.step(22,frame=death,action_version=ACTION_VERSION)
            except UnverifiedSemanticsError as exc:
                reason=str(exc)
            else:raise RuntimeError('Gate admitted a held action')
            reject=now_pair()
            assert reason=='Wait for a fresh admitted native decision'
            write(terr/'held.json',dict(frame=asdict(death),attempt=attempt,rejected=reject,requested_action=22,reason=reason))
        append(terr/'route.jsonl',dict(ordinal=n,action_id=action,command=reply.command,request_id=reply.request_id,
               before_sequence=before.sequence,before_sha256=before.raw_hash,after_sequence=reply.after.sequence,after_sha256=reply.after.raw_hash))
    held_seq=reply.after.raw['capture_alignment']['native_record_sequence']
    # Tail actual oracle state-change events. Disk-only idle checks send no query and no inputs.
    # Once its own top-level phase has cleared, a single CM state query obtains a new exact bracket.
    cutoff=time.monotonic()+10
    passive=None
    with log.open('rb') as stream:
        while time.monotonic()<cutoff:
            for event in read_new(stream):
                if event['seq']<=held_seq or event['kind']!='native_state':continue
                if native_phase(event['data']['payload'])==CLEAR:
                    passive=event;break
            if passive is not None:break
            time.sleep(.005)
    if passive is None:raise RuntimeError('Native settling not observed, no further action')
    if not reject['monotonic_ns']<passive['monotonic_ns']:
        write(terr/'outcome.json',dict(status='wait_rejected_after_passive_clear',frame=asdict(death),passive_seq=passive['seq']))
        return
    clear=gate.observe()
    write(terr/'refresh.json',dict(frame=asdict(clear),after_passive_sequence=passive['seq']))
    assert clear.phase==CLEAR and clear.sequence>death.sequence
    fresh=t.read_current()
    assert fresh.sequence==clear.sequence and fresh.raw_hash==clear.raw_sha256
    cs=fresh.raw['game_state']['combat_state']
    assert cs['hand'][2]['id']=='Strike_G' and [m['current_hp'] for m in cs['monsters']]==[0,30]
    assert cs['monsters'][0]['powers']==[] and cs['monsters'][0]['is_gone'] is True
    assert 22 in legal(fresh.raw) and 12 not in legal(fresh.raw) and cs['player']['energy']==1
    try:gate.step(22,frame=death,action_version=ACTION_VERSION)
    except Exception as exc:
        from silent_env.runtime import StaleFrameError
        assert isinstance(exc,StaleFrameError)
    else:raise RuntimeError('Stale capture admitted')
    applied=gate.step(22,frame=clear,action_version=ACTION_VERSION)
    write(terr/'follow_result.json',applied.as_dict())
    assert applied.status=='observed_transition' and applied.command=='play 3 1'
    cs=applied.after.raw['game_state']['combat_state']
    assert [m['current_hp'] for m in cs['monsters']]==[0,24] and cs['player']['energy']==0
    status=read(session/'status.json')
    assert status['pending'] is None and not status['quarantine']
    write(terr/'outcome.json',dict(status='hold_query_postsettlement_action_executed',held=asdict(death),clear=asdict(clear),
         passive_clear_seq=passive['seq'],passive_clear_monotonic_ns=passive['monotonic_ns'],final_request_id=applied.request_id,
         final_bridge_sequence=applied.after.sequence,training_eligible=False))


def run():
    for other in ('compact_fixture_neow_dripper_002','compact_fixture_neow_lament_002'):
        x=ROOT/'native_runtime'/other
        assert read(x/'process_exit.json')['pid']==read(x/'process.json')['pid']
    assert not (DEST/'process.json').exists(), 'A second launch is prohibited'
    runner=subprocess.Popen([sys.executable,str(ROOT/'scripts/native_runtime.py'),'launch','--instance',ID],
             cwd=ROOT,stdout=subprocess.DEVNULL)
    try:
        deadline=time.monotonic()+120
        while time.monotonic()<deadline:
            if runner.poll() is not None:raise RuntimeError('Game stopped before menu')
            f=DEST/'bridge/active_session.json'
            if f.exists():
                session=Path(read(f)['session_dir']);current=session/'current.json'
                if current.exists():
                    raw=read(current)['raw']
                    if raw.get('in_game') is False and raw.get('ready_for_command') is True and 'start' in raw.get('available_commands',[]):break
            time.sleep(.12)
        else:raise RuntimeError('Timed out before START; no retry')
        drive()
    except BaseException as exc:
        write(DEST/'live_error.json',dict(at=now(),error=repr(exc),trace=traceback.format_exc()))
        raise
    finally:
        p=DEST/'process.json'
        if p.exists() and runner.poll() is None:
            proc=read(p)
            r=read(DEST/'fixture_reservation.json')
            assert proc['launch_id']==r['launch_id'] and proc['cwd']==str(DEST/'game') and str(UUID(proc['launch_id']))==proc['launch_id']
            active=DEST/'bridge/active_session.json'
            s=Path(read(active)['session_dir']) if active.exists() else None
            if s is not None:
                assert read(s/'session.json')['parent_pid']==proc['pid']
                write(DEST/'close_before.json',dict(at=now(),pid=proc['pid'],bridge_status=read(s/'status.json')))
            os.kill(proc['pid'],signal.SIGTERM)
        runner.wait(timeout=25)
        assert (DEST/'process_exit.json').is_file()


if __name__=='__main__':
    {'stage':stage,'run':run}[sys.argv[1]]()
