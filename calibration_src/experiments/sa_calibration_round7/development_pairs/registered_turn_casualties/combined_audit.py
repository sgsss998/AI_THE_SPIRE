from . import fields,composed
def run():
    h=fields.HERE;db=fields.survey.d;sig=composed.interface_signature().state_sha256
    cases=[]
    for i in (1826,4568,6058):
        p=h/'integrated'/'routes'/sig/f'{i:04}.json';r=db.read(p)
        assert r['route']==db.sha(p.with_name(p.stem+'.json.gz')) and r['same_prefix']==r['old']<r['actions']
        cases.append(r)
    db.write(h/'INTEGRATED.json',dict(signature=sig,base=composed.base.interface_signature().state_sha256,with_corpse_hand=True,cases=cases))
if __name__=='__main__':run()
