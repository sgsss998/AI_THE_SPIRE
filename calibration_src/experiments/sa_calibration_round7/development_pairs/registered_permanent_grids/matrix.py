"""Compare two full original transformation matrices with the signed native kernel and its predecessor."""
from collections import Counter
import gzip
from pathlib import Path
from tempfile import TemporaryDirectory
from ...death_family.thief_rewards.observation.build import build
from . import capture,kernel
from .astrolabe_original import ADVANCE

def run():
    folder=capture.HERE;case=capture.campaign.read(folder/'CASE_1178.json');e,_,_=capture.replay(capture.edition,case['job'],case['actions'])
    names=e._source._backend.CARD_IDS;env=e._source._env
    sources=(folder/'matrix.cpp').read_text()
    with TemporaryDirectory() as temp:
        work=Path(temp)
        fixed=work/'matrix.cpp';fixed.write_text(kernel.source_text()+'\n'+sources)
        new=build(work,fixed,'_r7_astro_matrix')
        old_src=work/'old.cpp';old_src.write_text(sources.replace('_r7_astro_matrix','_r7_astro_old'))
        old=build(work,old_src,'_r7_astro_old')
    results=[]
    for label in ('curse-first','advanced'):
        file=folder/f'ORIGINAL_MATRIX_{label}.tsv.gz'
        with gzip.open(file,'rt') as stream:original=[line.rstrip('\n').split('\t') for line in stream]
        counts=Counter();examples=[]
        for role,version in [('original_simulator',old),('corrected_kernel',new)]:
            rows=version.all(env,ADVANCE.get(label,0));assert len(rows)==len(original)==7980
            for source,native in zip(original,rows,strict=True):
                assert native[0]==source[0]
                for j in (1,3,5):native[j]=names[int(native[j])]
                if native!=source:
                    counts[role]+=1
                    if len(examples)<3:examples.append(dict(role=role,original=source,simulator=native))
        assert not counts['corrected_kernel'] and (counts['original_simulator']>0 if label=='advanced' else counts['original_simulator']==0)
        results.append(dict(original_matrix=capture.campaign.sha(file),branch=label,ordered_triples=len(original),mismatches=dict(counts),examples=examples))
        print(label,counts,flush=True)
    capture.campaign.write(folder/'MATRICES.json',dict(registered_source=capture.campaign.sha(folder/'CASE_1178.json'),results=results))
if __name__=='__main__':run()
