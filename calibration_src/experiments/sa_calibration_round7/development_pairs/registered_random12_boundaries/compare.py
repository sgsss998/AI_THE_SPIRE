"""Replay every real input through the edition with Ranwid's room and a separate green key."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_dagger_roster.integration import geometry_for
from ..registered_emerald_comparison import compare as original
from ..registered_family_candidate import originals as family
from . import candidate,session

geometry = geometry_for(candidate.runtime, family.geometry)

def registered():
    sig=candidate.interface_signature()
    parent,decoded=family.registered()
    if (candidate.base.interface_signature()!=parent or sig.actions!=parent.actions
            or sig.observation_dimension!=parent.observation_dimension):
        raise ValueError('Wrong Ranwid comparator geometry')
    return sig,decoded

def controls(prev):
    def bound(row,f):
        g=row['before']['raw']['game_state']
        return (f.page==session.LEAVE and int(f.state.vector[9])==session.EVENT
                and g['screen_type']=='EVENT' and g['screen_state'].get('event_id')=='WeMeetAgain'
                and g.get('choice_list')==['leave'] and row['legal']==[110]
                and [a for a,x in enumerate(f.supported_actions) if x]==[110])
    def forward(row,f,e):
        if bound(row,f) and row['command']=='choose 0' and row['aid']==110:
            return 110,dict(event='WeMeetAgain',option='leave',slot=0)
        return prev.original_action(row,f,e)
    def reverse(a,row,f,e):
        if bound(row,f) and a==110:return 'choose 0'
        return prev.model_to_original(a,row,f,e)
    def inspect(f,e,row):
        out=prev.inspect(f,e,row)
        if not bound(row,f):return out
        return dict(out,unbound=[x for x in out['unbound'] if x['retail_action']!=110],
                    missing=[x for x in out['missing'] if x!=110],
                    unmatched_model_actions=[x for x in out['unmatched_model_actions'] if x!=110])
    return SimpleNamespace(**dict(vars(prev),original_action=forward,model_to_original=reverse,inspect=inspect))

def compose(previous):
    methods=controls(original.wrap(previous.methods))
    return family.joint.previous.compose(SimpleNamespace(**dict(vars(previous),methods=methods)))

base=bind(family.joint.base,registered=registered)
build=bind(family.joint.previous.build,registered=registered,geometry=geometry,base=base,compose=compose)
compare=bind(family.joint.previous.run,registered=registered,edition=candidate,geometry=geometry,build=build)
run=bind(family.joint.run,compare=compare,campaign=SimpleNamespace(files=family.campaign.files,HERE=original.HERE.parent/'registered_random12_boundaries'),edition=candidate)

if __name__=='__main__':
    import sys
    for index in map(int,sys.argv[1:]):run(index)
