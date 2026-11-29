from . import edition,source
def run():
    c=source.campaign;h=source.HERE;sig=edition.interface_signature().state_sha256
    n=c.read(h/'NATURAL.json');p=c.read(h/'PAIRED.json');tests=c.read(h/'NEGATIVE.json')
    assert {n['signature'],p['signature'],tests['signature']}=={sig}
    assert n['repeat']['matched'] and n['reason']=='loss' and n['floor']==16 and n['inputs']==315 and not n['partial'] and not n['semantic']
    assert len(p['branches'])==4 and p['refusals']==2 and len(tests['rejected'])==7
    entries={f.name:c.sha(f) for f in sorted(h.iterdir()) if f.is_file() and f.name!='FILES.json'}
    c.write(h/'FILES.json',dict(signature=sig,geometry=[3652,224],picker_files=c.sha(h.parent/'FILES.json'),
        loot_source=c.sha(source.CASE),files=entries))
    print(len(entries),c.sha(h/'FILES.json'),sig)
if __name__=='__main__':run()
