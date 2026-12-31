"""Keep real automatic save bytes for a designated later segment, without touching its live directory."""
from pathlib import Path
from hashlib import sha256
import base64,gzip,json,sys
HERE=Path(__file__).resolve().parent.parent
def capture(tag):
    target=HERE/f'original-inputs-991784430-{tag}.jsonl'
    for cfg in Path('/private/tmp').glob('r7-act4-original-*/plan'):
        if json.loads(cfg.read_bytes()).get('journal')!=str(target):continue
        for src in (cfg.parent/'game/saves').glob('THE_SILENT.autosave*'):
            b=src.read_bytes();a=base64.b64decode(b)
            try:r=json.loads(bytes(v^b'key'[i%3] for i,v in enumerate(a)))
            except ValueError:continue
            if r['seed']!=991784430:raise ValueError('Wrong ordinary run')
            code=''.join(str(int(r['has_'+k+'_key'])) for k in ('ruby','emerald','sapphire'))
            root=HERE/'native_checkpoints';root.mkdir(exist_ok=True)
            stem=f"{tag}-f{r['floor_num']}-{code}"
            fields=['seed','seed_set','floor_num','act_num','ascension_level','current_health','max_health','gold','current_room','has_ruby_key','has_emerald_key','has_sapphire_key','post_combat']
            dest=root/(stem+'.json')
            if not dest.exists():
                dest.write_text(json.dumps(dict(replay=tag,file=src.name,native_save_sha256=sha256(b).hexdigest(),fields={k:r.get(k) for k in fields}),indent=2)+'\n')
                (root/(stem+'.autosave.gz')).write_bytes(gzip.compress(b,mtime=0))
if __name__=='__main__':capture(sys.argv[1])
