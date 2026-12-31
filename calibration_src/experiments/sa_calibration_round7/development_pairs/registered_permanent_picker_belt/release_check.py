"""Verify the 72 public original/model comparisons from the sealed manifest without private failure logs."""
from hashlib import sha256
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent
def digest(path):return sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_bytes())

def verify(root=HERE):
    sealed=read(root/'RESULT.json')
    manifest=read(root/'FILES.json')
    public=read(root/'RELEASE_DIAGNOSTICS.json')
    assert digest(root/'FILES.json')==sealed['manifest']==public['manifest']
    assert sealed['signature']==manifest['signature']==public['signature']
    compare=root/'replays'/sealed['signature']
    assert {k:v['private_sha256'] for k,v in public['superseded'].items()}==manifest['superseded_fixture_failures']
    counts={}
    for group,prefix in [('paired_originals',None),('supplemental_originals','CLOCK')]:
        records=manifest[group]
        for name,entry in records.items():
            original=root/name
            kind=name.split('_')[0]
            paired=compare/((prefix or {'RETAIL':'PAIR','SMITH':'PAIRED_SMITH'}[kind])+'_'+name.split('_',1)[1])
            assert digest(original)==entry['raw'] and digest(paired)==entry['paired']
            assert read(original)['source']==manifest['retail']
            evidence=read(paired)
            assert evidence['signature']==sealed['signature'] and evidence['original']==entry['raw']
            counts[kind]=1+counts.get(kind,0)
    assert counts=={'CAUSAL':35,'RETAIL':27,'SMITH':10}
    for name,row in public['superseded'].items():
        matching=manifest['paired_originals'][row['replacement']]
        assert row['classification']=='superseded_failed_fixture' and row['admitted_as_pass'] is False
        assert matching['raw']==row['replacement_sha256'] and name not in manifest['paired_originals']
    return counts

if __name__=='__main__':print(verify())
