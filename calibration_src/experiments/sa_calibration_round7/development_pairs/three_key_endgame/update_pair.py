"""Replace only original branches whose input bytes changed, then prove every recorded digest still matches."""
from . import cultist_pair
from .source import HERE,campaign
def run():
    baseline=campaign.read(HERE/'CULTIST_PAIRED.json')
    if baseline['version']!=cultist_pair.belt_edition.interface_signature().state_sha256:
        raise RuntimeError('Interface changed; run the complete comparison')
    rows={r['branch']:r for r in baseline['branches']}
    update=[name for name in cultist_pair.OPS if name not in rows or rows[name]['source']!=campaign.sha(HERE/'cultist_retail'/(name+'.json.gz'))]
    if update:
        cultist_pair.run(update)
        for v in campaign.read(HERE/'PAIRED_SELECTION.json')['branches']:rows[v['branch']]=v
    for name,r in rows.items():assert r['source']==campaign.sha(HERE/'cultist_retail'/(name+'.json.gz'))
    assert set(rows)==set(cultist_pair.OPS)
    baseline.update(branches=[rows[k] for k in cultist_pair.OPS],waiting=[])
    campaign.write(HERE/'CULTIST_PAIRED.json',baseline)
if __name__=='__main__':run()
