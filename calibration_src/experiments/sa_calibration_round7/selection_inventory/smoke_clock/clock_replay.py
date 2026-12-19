"""Replay the actual original command spacing as well as the natural reward boundary."""
import json
from . import native,kernel,runtime,session
from .paired import initial, data
from ...campaign import write
from ...wall.verify import step,legal

def run():
    raw=json.loads((kernel.HERE/'ORIGINAL_CLOCK_WITH_NATIVE.json').read_text())
    real=raw['potion'];e,s,f=initial(runtime.parent)
    commands=[x for x in raw['clock_readings'] if x['kind'] in ('before_command','after_command') and x['command'].startswith('potion use')]
    a,b,c,d=commands
    assert a['command']==b['command']=='potion use 1' and c['command']==d['command']=='potion use 0'
    ticks=lambda x:native.remaining(x['float_bits'],x['escaping'])
    assert (ticks(a),ticks(b),ticks(c),ticks(d))==(0,151,151-(c['frame']-b['frame']),151-(c['frame']-b['frame']))
    f=step(s,f,71);assert f.state.vector[-1]==ticks(b)
    f=s.step(70,frame_id=f.frame_id,action_version=f.action_version,elapsed_ticks=c['frame']-b['frame'])
    assert f.state.vector[-1]==ticks(d) and f.state.vector[:2]==(39,71)
    rec=dict(command='potion use 1',before=real[0]['raw'],after=real[1]['raw'])
    clock=dict(before=dict(float_bits=d['float_bits'],is_escaping=True),after=dict(float_bits=0,is_escaping=False))
    receipt=native.natural_wait(real[-2]['raw'],real[-1]['raw'],f,smoke_receipt=rec,clock=clock)
    assert receipt and receipt['original_inputs']==0
    bad=native.natural_wait(real[-2]['raw'],real[-1]['raw'],f,smoke_receipt=rec,clock=clock,intervening_commands=['end'])
    assert bad is None
    before=data(e,f);f=step(s,f,223);assert f.page=='COMBAT_REWARD' and f.state.vector[:2]==(39,71)
    write(kernel.HERE/'TIMED_PAIRED.json',dict(seed=15,native_prefix=60,commands=commands,observed_difference_in_frames=c['frame']-b['frame'],
         before_wait=before,after_wait=data(e,f),native_wait_receipt=receipt,ticks_checked=sum(x['kind']=='after_update' for x in raw['clock_readings'])))
    print('timed input',c['frame']-b['frame'],f.state.vector[:2])
if __name__=='__main__':run()
