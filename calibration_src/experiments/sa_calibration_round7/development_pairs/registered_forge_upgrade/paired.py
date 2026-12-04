"""Validate physical deck positions, undo, and the selected upgrade against the original game."""
from . import source,edition
from ..registered_paid_removals import source as registered
from ..following_combat.capture import step,legal
from ..registered_wheel_removal.source import current
from ... import campaign

def compare(pick):
    native=campaign.read(source.HERE/f'ORIGINAL_{pick}.json')
    e,s,f=registered.opening(source.INDEX,edition)
    frames=[]
    for action in (110,110,173,110+pick,172):
        frames.append(f)
        assert action in legal(f),(f.page,action,legal(f))
        f=step(s,f,action)
    frames.append(f)
    for j,(r,f) in enumerate(zip(native['rows'],frames,strict=True)):
        now=current(e,f) if j==5 else None
        assert tuple(f.state.vector[:3])==(r['hp'],r['max_hp'],r['gold'])
        if j in (1,3):
            n=len(r['shown'])
            assert list(f.state.vector[2684:2684+n])==[203+i for i in r['shown']]
            assert legal(f)==list(range(110,110+n))
        if j in (2,4):
            assert set(legal(f))=={172,173}
            slot=0 if j==2 else pick
            assert r['confirm'] and {'confirm','cancel'}<=set(r['commands'])
            assert native['rows'][j-1]['chosen_position']==r['shown'][slot] and f.state.vector[325+6*slot]==1
        if j==5:
            assert legal(f)==[110] and now['master']==[c[1:]+[0,False] for c in r['deck']]
            assert now['held']==r['relics']
    exit_frame=step(s,frames[-1],110)
    assert exit_frame.state.vector[6]==5
    return dict(pick=pick,physical=native['selected_position'],native=campaign.sha(source.HERE/f'ORIGINAL_{pick}.json'),
                matched_frames=len(frames),eligible=len(native['rows'][1]['shown']),card=native['rows'][-1]['deck'][native['selected_position']][1:])
def run():
    groups=[compare(i) for i in (1,23,26)]
    campaign.write(source.HERE/'PAIRED.json',dict(signature=edition.interface_signature().state_sha256,groups=groups))
    print(groups,flush=True)
if __name__=='__main__':run()
