"""Look only at automatic saves of our identified normal desktop replays; keep their original hashes and key bits."""
import base64
import gzip
import hashlib
import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent

def capture():
    dest=HERE/'native_checkpoints';dest.mkdir(exist_ok=True);got=[]
    for config in Path('/private/tmp').glob('r7-act4-original-*/plan'):
        cfg=json.loads(config.read_bytes());journal=Path(cfg.get('journal',''))
        if journal.parent!=HERE:continue
        tag=journal.stem.removeprefix(f"original-inputs-{cfg['seed']}-")
        if tag not in ('three-keys','heart-full'):continue
        for path in (config.parent/'game/saves').glob('THE_SILENT.autosave*'):
            source=path.read_bytes()
            try:blob=base64.b64decode(source);raw=json.loads(bytes(v^b'key'[i%3] for i,v in enumerate(blob)))
            except ValueError:continue
            if raw['seed']!=cfg['seed']:raise ValueError('Unrelated original save')
            bits=[raw['has_'+k+'_key'] for k in ('ruby','emerald','sapphire')]
            code=''.join(str(int(b)) for b in bits)
            stem=f"{tag}-f{raw['floor_num']}-{code}"
            receipt=dest/(stem+'.json')
            if receipt.exists():continue
            digest=hashlib.sha256(source).hexdigest()
            keys=('seed','seed_set','floor_num','act_num','ascension_level','current_health','max_health','gold','current_room',
                  'has_ruby_key','has_emerald_key','has_sapphire_key')
            doc=dict(replay=tag,kind='automatic original save from this fresh ordinary run',file=path.name,
                     native_save_sha256=digest,fields={k:raw.get(k) for k in keys})
            receipt.write_text(json.dumps(doc,indent=2)+'\n')
            (dest/(stem+'.autosave.gz')).write_bytes(gzip.compress(source,mtime=0))
            got.append((stem,bits))
    print(got)
if __name__=='__main__':capture()
