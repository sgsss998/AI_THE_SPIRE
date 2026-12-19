"""Seal the executable bridge, its independent originals, inherited inputs and the signed development results."""
from .archive import HERE,campaign
from ..position import position

def run():
    q=campaign.read(HERE/'NINE_PAIR.json');a=campaign.read(HERE/'NATURAL.json');o=campaign.read(HERE/'ORIGINAL_6.json');seven=campaign.read(HERE/'SEVEN_REGRESSION.json')
    assert a['signature']==q['signature']==o['signature']['state_sha256']==seven['signature']
    assert q['source_damage']==campaign.sha(HERE/'ORIGINAL_RIGHTS.json') and a['semantic_counts']=={} and a['natural_inputs']==387
    assert not any(q['subset_checks'][k] for k in ('missing','unbound','unmatched_model_actions')) and len(q['reverse_map'])==11
    inputs={}
    for name,peer in [('ORIGINAL_CALLBACK.json','capture_peer.py'),('ORIGINAL_BOUND.json','snapshot_peer.py'),('ORIGINAL_RIGHTS.json','rights_peer.py')]:
        data=campaign.read(HERE/name)
        assert data['peer_sha256']==campaign.sha(HERE/peer)
        for key,digest in data['fixture_sources'].items():
            source={'FixtureLeader.java':position.HERE/'FixtureLeader.java','NaturalHand.java':HERE/'NaturalHand.java','WaveProbe.java':HERE.parent/'WaveProbe.java','NativeMenu.java':HERE/'NativeMenu.java'}[key]
            assert campaign.sha(source)==digest
            inputs[str(source.relative_to(campaign.HERE))]=digest
    sources={f.name:campaign.sha(f) for f in sorted(HERE.iterdir()) if f.is_file() and f.name!='PUBLIC_FILES.json'}
    components=('campaign.py','compare.py','controls.py','physical.py','restore.py','edition.py','inner.py','core_entry.py','process_entry.py','registered_inner.py')
    import hashlib,json
    comparator_hash=hashlib.sha256(json.dumps({n:sources[n] for n in components},sort_keys=True).encode()).hexdigest()
    campaign.write(HERE/'PUBLIC_FILES.json',dict(edition='experiments.sa_calibration_round7.development_pairs.gremlin_live_targets.wide.edition',
        parent_core='experiments.sa_calibration_round7.verified_original_gifts',base_wide='experiments.sa_calibration_round7.settled_rare_and_boss_income',
        signature=q['signature'],width=q['dims'],comparator_sha256=comparator_hash,inputs=inputs,
        narrow_manifest_sha256=campaign.sha(HERE.parent/'PUBLIC_FILES.json'),original_controlled=q['source_damage'],files=sources))
if __name__=='__main__':run()
