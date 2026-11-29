"""Verify both model and runner geometry before stamping the branch evidence."""
from . import source,verify,edition,core_entry

def run():
    home=source.HERE;sig=edition.interface_signature();sig.assert_model_dimensions(3652,224)
    result=verify.verify();assert result==source.campaign.read(home/'RESULT.json')
    files={p.name:source.campaign.sha(p) for p in sorted(home.iterdir()) if p.is_file() and p.name!='FILES.json'}
    inventory=dict(edition=edition.__name__,signature=sig.state_sha256,core=core_entry.interface_signature().state_sha256,
        parent=source.parent.interface_signature().state_sha256,core_wrap=core_entry.__name__+'.wrap',files=files)
    receipt=home/'FILES.json'
    if receipt.exists():assert source.campaign.read(receipt)==inventory
    else:source.campaign.write(receipt,inventory)
    print(len(files),source.campaign.sha(receipt))
if __name__=='__main__':run()
