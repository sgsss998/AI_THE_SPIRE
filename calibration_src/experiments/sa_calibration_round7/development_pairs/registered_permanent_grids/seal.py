"""Pin the reproducible #1178 fixtures, original outputs and versioned simulator checks."""
from . import capture,edition

def seal():
    folder=capture.HERE
    read=lambda name:capture.campaign.read(folder/name)
    sha=lambda name:capture.campaign.sha(folder/name)
    check=read('CHECK.json')
    signature=edition.interface_signature().state_sha256
    assert check['signature']==read('NEGATIVE.json')['signature']==read('PARASITE.json')['signature']==signature
    assert check['frames']==27 and check['natural']['old_boundary']==312 and check['natural']['decisions']==424
    assert check['natural']['unchanged_prefix'] and check['natural']['partial']==0 and check['natural']['reason']=='loss'
    assert read('PARASITE.json')['original']==sha('ASTRO_parasite.json')
    assert read('CURSE_POOL.json')['pairs']==90
    matrices=read('MATRICES.json')['results']
    assert [m['mismatches'] for m in matrices]==[{},dict(original_simulator=760)]
    assert all(m['ordered_triples']==7980 for m in matrices)
    files=set("""
        CASE_1178.json capture.py astrolabe_original.py astrolabe_peer.py AstroRng.java AstroMatrix.java
        ASTRO_POSITION.json ASTRO_PHYSICAL.json astro_kernel.cpp astro_session.py kernel.py core_entry.py
        process_entry.py map_entry.py panache_entry.py edition.py controlled_rng.cpp physical.py
        verify.py CHECK.json matrix.cpp matrix.py MATRICES.json curse_pool.cpp curse_pool.py CURSE_POOL.json
        test_grid.py NEGATIVE.json parasite.py PARASITE.json ASTRO_parasite.json REPORT.md seal.py
    """.split())
    for branch in check['branches']:
        name='ASTRO_'+branch['branch']+'.json'
        assert branch['original']==sha(name) and read(name)['peer_sha256']==sha('astrolabe_peer.py')
        files.add(name)
    for row in matrices:
        label=row['branch']
        orig='ORIGINAL_MATRIX_'+label+'.tsv.gz'
        ui='MATRIX_'+label+'.json'
        assert row['original_matrix']==read(ui)['matrix_sha256']==sha(orig)
        assert read(ui)['peer_sha256']==sha('astrolabe_peer.py')
        files.update((orig,ui))
    capture.campaign.write(folder/'ASTRO_FILES.json',dict(signature=signature,files={name:sha(name) for name in sorted(files)}))
    print(sha('ASTRO_FILES.json'),len(files),flush=True)

if __name__=='__main__':seal()
