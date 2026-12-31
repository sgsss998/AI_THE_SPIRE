"""Retain the original relic source identity and the decisive branch without publishing game code."""
import hashlib,json
from pathlib import Path
from zipfile import ZipFile
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL

def run():
    assert hashlib.sha256(JAR.read_bytes()).hexdigest()==RETAIL
    cls='relics.DarkstonePeriapt'
    name,code=next((name,code) for name,code in dump((cls,))[cls].items() if name.startswith('onObtainCard('))
    assert '.color:' in code[1] and 'CardColor.CURSE:' in code[2] and code[3].endswith('IF_ACMPNE ->45') and code[-1]=='45: RETURN'
    assert 'increaseMaxHp' in ' '.join(code) and any('BIPUSH 6' in op for op in code)
    with ZipFile(JAR) as z:class_sha=hashlib.sha256(z.read('com/megacrit/cardcrawl/relics/DarkstonePeriapt.class')).hexdigest()
    proof=dict(retail=RETAIL,class_sha256=class_sha,method=name,
               normalized_method_sha256=hashlib.sha256(json.dumps(code,separators=(',',':')).encode()).hexdigest(),
               trigger='acquired card has curse color',on_other_colors='return before HP change')
    Path(__file__).with_name('HOOK.json').write_text(json.dumps(proof,indent=2)+'\n')
if __name__=='__main__':run()
