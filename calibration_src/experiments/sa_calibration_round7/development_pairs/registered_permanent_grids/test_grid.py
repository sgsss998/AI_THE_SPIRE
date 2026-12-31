"""Permanent checks for card instance selection and retrying after a rejected third choice."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from . import capture,edition,astro_session

def run():
    directory=capture.HERE
    item=capture.campaign.read(directory/'CASE_1178.json')
    engine,session,initial=capture.replay(edition,item['job'],item['actions'])
    candidates=engine._boss_cards.positions
    assert initial.page==astro_session.old.PAGE and len(candidates)==21 and 0 not in candidates
    pick=lambda pos:110+candidates.index(pos)
    record=[]
    def submit(frame,action):
        return session.step(action,frame_id=frame.frame_id,action_version=frame.action_version)
    for action in (110+len(candidates),-1):
        try:submit(initial,action)
        except (ValueError,IndexError,UnverifiedSemanticsError):pass
        else:raise AssertionError('Accepted an unoffered card')
        assert engine._boss_cards.selected==()
        record.append(dict(unoffered=action))
    gate=Barrier(2)
    def concurrent(_):
        gate.wait()
        try:return submit(initial,pick(1))
        except StaleFrameError:return None
    with ThreadPoolExecutor(max_workers=2) as pool:frames=list(pool.map(concurrent,range(2)))
    committed=[f for f in frames if f is not None]
    assert len(committed)==1 and engine._boss_cards.selected==(1,)
    record.append(dict(concurrent_inputs=2,committed=1))
    first=committed[0];second=submit(first,pick(2))
    grid=engine._boss_cards;stream=grid.mixed_rng
    env=engine._source._env
    before=(env.steps,tuple(env.observe()))
    grid.mixed_rng=(*stream[:2],stream[2]+1)
    try:submit(second,pick(18))
    except Exception as error:assert 'Stale transformation RNG' in str(error),error
    else:raise AssertionError('Accepted stale transformation RNG')
    finally:grid.mixed_rng=stream
    assert grid.selected==(1,2) and (env.steps,tuple(env.observe()))==before
    record.append(dict(rejected='stale_rng',preserved=[1,2]))
    # A failed internal receipt invalidates the public wrapper's frame.
    # Restore the same seed and decisions using only the supported interface.
    engine,session,restored=capture.replay(edition,item['job'],item['actions'])
    second_retry=submit(submit(restored,pick(1)),pick(2))
    assert second_retry.state.vector==second.state.vector
    final=submit(second_retry,pick(18))
    assert final.supported_actions[171]
    receipt=capture.campaign.read(directory/'ASTRO_curse-last.json')['rows'][-1]['deck']
    assert [(engine._source._backend.CARD_IDS[k-1],n) for k,n in capture.items.deck(final.state.vector)]==[tuple(c[:2]) for c in receipt]
    record.append(dict(retry='public_replay_matched_original'))
    capture.campaign.write(directory/'NEGATIVE.json',dict(signature=edition.interface_signature().state_sha256,checks=record))
    return record

def test_physical_grid():assert len(run())==5

if __name__=='__main__':print(run(),flush=True)
