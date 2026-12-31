"""Exercise previously signed exhausted-card and single-card landing waits under the new outer observer."""
from . import source,complete,receipts
from ..registered_selection_controls import source as hand,timing
from ..registered_liquid_flight import known
from ..registered_hand_bottle_rules.bark import souls
from ...deep_state.roster_offers.gate import verify_extra

def run():
    sig=complete.interface_signature();folder=source.HERE/'replays'/sig.state_sha256;folder.mkdir(parents=True,exist_ok=True);records=[]
    def test(e,s,f,operation):
        assert not f.grid_clock and f.supported_actions[223];n=source.old.hand.step(s,f,223)
        assert not complete.checks.audit_frame(n) and not complete.checks.audit_transition(f,223,n)
        with complete.geometry.for_runtime(complete),complete.geometry.using(sig):
            shape=complete.geometry.current();receipt=receipts.note(f,223,n,0,complete.geometry);assert receipt['operation']==operation
            row=dict(actions=[223],extended_actions=[receipt],model_interface=dict(version=shape.version,actions=shape.actions,observation=shape.width));receipts.verify_extra(row,shape,verify_extra)
        records.append(receipt)
    c=hand.files.read(hand.HERE/f'CASE_6248.json');e,s,f=hand.hand.replay(complete,c['job'],c['prefix']+[70,110,172]);assert timing.exhaust.read(f.state.vector) is not None;test(e,s,f,'wait_exhaust_cost_reset')
    job,raw=known.source.original.registration(known.source.original.FOLDER/'1301.json.gz');e,s,f=hand.hand.replay(complete,job,raw['actions'][:-2]);assert souls.decode(f.state.vector)[0];test(e,s,f,'wait_discard_landing')
    source.files.write(folder/'PRIOR_TIMERS.json',dict(signature=sig.state_sha256,records=records));print('ok, both inherited waits',flush=True)
if __name__=='__main__':run()
