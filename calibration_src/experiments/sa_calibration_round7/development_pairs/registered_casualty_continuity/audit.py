from . import candidate,original

def run():
    h=original.HERE;db=original.parent.direct.survey.d;sig=candidate.interface_signature().state_sha256;cases=[]
    for i,n,count in ((1826,6,198),(4568,10,165),(6058,7,148)):
        folder=h/'ordered' if i==6058 else h
        raw=folder/f'ORIGINAL_{i}_present.json';native=db.read(raw)
        matched=folder/'paired'/sig/f'{i}.json';data=db.read(matched)
        assert native['status']=='settled' and data['original']==db.sha(raw) and data['signature']==sig
        assert len(data['rows'])==n and all(not row['differences'] and row['menu'] for row in data['rows'])
        assert any(row['page']=='HAND_SELECT' for row in data['rows'])
        path=h/'routes'/sig/f'{i:04}.json';route=db.read(path)
        assert route['same_prefix']==route['old']<route['actions']==count and route['route']==db.sha(path.with_suffix('.json.gz'))
        cases.append(dict(index=i,states=n,pair=db.sha(matched),native=db.sha(raw),route=route))
    block=lambda path:[x['player']['block'] for x in db.read(path)['rows']]
    assert block(h/'ordered/ORIGINAL_6058_present.json')==[10,0,7,7,7,12,12]
    assert block(h/'ORIGINAL_6058_present.json')==[10,0,8,8,8,13]
    assert db.read(h/'ordered_attempt/unsettled_6058.json')['status']=='timed_out'
    db.write(h/'AUDIT.json',dict(signature=sig,parent=candidate.base.interface_signature().state_sha256,
        original_decisions=sum(c['states'] for c in cases),cases=cases,scope='same enemy turn after the independently proved casualty'))
    db.write(h/'FILES.json',{str(p.relative_to(h)):db.sha(p) for p in sorted(h.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.name!='FILES.json'})
    print(sig,len(cases),sum(c['states'] for c in cases))
if __name__=='__main__':run()
