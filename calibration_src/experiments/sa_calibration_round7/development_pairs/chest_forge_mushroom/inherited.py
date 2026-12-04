"""Check both model geometries and replay the inherited original late-game decisions on this edition."""
from dataclasses import replace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from silent_env.interface import InterfaceMismatch
from ..casualty_and_endgame import core_entry as parent_core,edition as parent,endgame,deep_audit
from ..three_key_endgame import terminal,belt,dream
from . import campaign,core_entry,edition

PARENT='7443479093f07cfc4273e850d25d4917e63fa2f66ba746d0173edd802c9f3ad3'

def registration():
    old=parent.interface_signature();new=edition.interface_signature();core=core_entry.interface_signature()
    assert old.state_sha256==PARENT and new.state_sha256!=old.state_sha256
    assert core_entry.wrap(parent_core).interface_signature()==core
    new.assert_matches(new.metadata());new.assert_model_dimensions(3652,224);core.assert_model_dimensions(3430,224)
    refused=[]
    for label,checker,arguments in (
        ('parent tag at joined entry',new.assert_matches,(old.metadata(),)),
        ('joined tag at parent entry',old.assert_matches,(new.metadata(),)),
        ('core width at full entry',new.assert_model_dimensions,(3430,224)),
        ('wrong action width',new.assert_model_dimensions,(3652,223))):
        try:checker(*arguments)
        except InterfaceMismatch:refused.append(label)
        else:raise AssertionError(label)
    physical=('actions','observation_dimension','card_registry_sha256','action_contract_sha256','action_coordinates',
              'backend_build_sha256','backend_commit','backend_observation_version','backend_observation_dimension','backend_actions')
    assert all(getattr(new,k)==getattr(old,k) for k in physical)
    # A same-numbered model input that quietly excludes doubled or reordered rules must be rejected.
    session=edition.make_session();f=session.reset(35)
    assert not edition.checks.audit_frame(f)
    name=f.state.state_version
    for label,bad in (
        ('missing forge tag',name.replace(core_entry.forge.TAG,'')),
        ('duplicate mushroom tag',name+core_entry.mushroom.TAG),
        ('wrong reward order',name.replace(core_entry.chest.TAG,'!').replace(core_entry.forge.TAG,core_entry.chest.TAG).replace('!',core_entry.forge.TAG))):
        corrupted=replace(f,state=replace(f.state,state_version=bad))
        try:edition.checks.audit_frame(corrupted)
        except (ValueError,RuntimeError):refused.append(label)
        else:raise AssertionError(label)
    campaign.files.write(campaign.HERE/'PARENT.json',dict(parent=old.state_sha256,core_parent=parent_core.interface_signature().state_sha256,
        joint=new.state_sha256,core=core.state_sha256,unchanged_geometry={k:getattr(new,k) for k in physical},
        refused=refused,endgame_rules=[terminal.TAG,belt.TAG,dream.TAG]))

def run(label):
    if label=='registration':registration()
    elif label=='terminal_audit':bind(deep_audit.run,campaign=campaign,edition=edition)()
    else:bind(endgame.run,campaign=campaign,edition=edition)(label)
    print(label,flush=True)

if __name__=='__main__':
    import sys
    for label in sys.argv[1:] or ('registration','terminal','terminal_audit','belt','dream'):run(label)
