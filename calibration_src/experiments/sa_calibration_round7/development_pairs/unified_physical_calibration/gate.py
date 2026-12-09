"""Open the registered model by signature, preserving the upstream process provenance."""
from dataclasses import replace
from . import campaign, core_entry, edition
from ..floor_ten_shop import edition as shop
from ...deep_state.historical_routes.current.build_paths.late_branches.nightmare_state.wide import geometry

REGISTERED='fffc853e2772305d1e2779e2fd07ff91e3c518520a0a68a371eabd9c53d73d68'

def open_registered(signature=REGISTERED, **engine_options):
    actual = edition.interface_signature()
    if signature != REGISTERED or actual.state_sha256 != REGISTERED:
        raise ValueError('Unregistered physical model')
    with geometry.for_runtime(edition):
        shape = geometry.describe(actual)
    actual.assert_model_dimensions(3652,224)
    if (shape.width,shape.actions)!=(3652,224):
        raise ValueError('Wrong signed observation and action width')
    engine=edition.make_engine(**engine_options)
    return engine,edition.make_session(engine)

def run():
    sig=edition.interface_signature()
    old=shop.interface_signature()
    engine,session=open_registered()
    f=session.reset(1)
    assert len(f.state.vector)==3652 and len(f.supported_actions)==224 and not edition.checks.audit_frame(f)
    assert f.state.state_version==sig.state_version and old.state_sha256!=sig.state_sha256
    assert engine._source._env is not None
    bad=[]
    for label,name in [('lost prior shop', f.state.state_version.replace(core_entry.parent.TAG,'')),
                       ('lost city',f.state.state_version.replace(core_entry.city.TAG,'')),
                       ('lost native fourth',f.state.state_version.replace(core_entry.compact.TAG,'')),
                       ('repeated elite',f.state.state_version+core_entry.incense.TAG),
                       ('swapped rules',f.state.state_version.replace(core_entry.city.TAG,'@x@').replace(
                           core_entry.astrolabe.TAG,core_entry.city.TAG).replace('@x@',core_entry.astrolabe.TAG))]:
        try:edition.checks.audit_frame(replace(f,state=replace(f.state,state_version=name)))
        except ValueError:bad.append(label)
        else:raise AssertionError(label)
    for key in (old.state_sha256,''):
        try:open_registered(key)
        except ValueError:bad.append('foreign signature' if key else 'missing signature')
        else:raise AssertionError('Unexpected registered interface')
    metadata={n: getattr(sig,n) for n in ('actions','observation_dimension','action_coordinates',
                'action_contract_sha256','backend_commit','backend_actions','backend_observation_dimension')}
    assert all(getattr(old,k)==v for k,v in metadata.items())
    campaign.files.write(campaign.HERE/'INTERFACE.json',dict(signature=REGISTERED,parent=old.state_sha256,
            core=core_entry.interface_signature().state_sha256,geometry=metadata,rejected=bad))
if __name__=='__main__':run()
