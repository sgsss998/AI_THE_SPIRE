from . import native,check_louse,candidate
from ..registered_looter_terminal.audit import read_packed
def run():
    h=native.HERE;db=native.previous.campaign.files;data=db.read(h/'MODEL.json')
    sig=candidate.interface_signature().state_sha256;assert sig==data['signature']
    checks=[]
    for group in data['louse']:
        p=h/f"ORIGINAL_louse_{group['slot']}.json.gz";checks.append(dict(original=db.sha(p),**check_louse.verify(group,read_packed(p),data['journal'])))
    db.write(h/'LOUSE.json',dict(signature=sig,source=db.sha(h/'MODEL.json'),checks=checks))
    print(sig,checks)
if __name__=='__main__':run()
