from .original import LOCAL
from ..plan import HERE,io


def run():
    report=io.read(LOCAL/'COMPARISON.json');assert report['natural_floor']==10 and report['terminal_key']
    assert (report['original_inputs'],report['registered_inputs'],report['terminal_hp'],report['terminal_gold'])==(188,186,0,130)
    assert not report['original_differences'] and not report['identity_exceptions'] and report['first_raw_original_difference'] is None
    assert (report['physical_ids'],report['uuid_occurrences'])==(65,5693)
    assert all(report['checks_by_original_state_field'][f]==189 for f in ('screen_type','floor','current_hp','max_hp','gold','deck','relics','potions','room_type'))
    assert report['negative_claims'] and all(report['negative_claims'].values())
    w=report['window'];g=report['automatic_key'];transition=report['original_movement']
    assert not w[-1]['sapphire_at_send'] and not w[-1]['before_key'] and w[-1]['after_key']
    assert w[-1]['at_ms']<g['time_ms']<=transition[0]['time_ms']<=transition[1]['time_ms']
    assert all(x['sapphire'] for x in transition)
    files={str(f.relative_to(LOCAL)):io.sha(f) for f in sorted(LOCAL.rglob('*')) if f.is_file() and f!=LOCAL/'FILES.json' and '__pycache__' not in f.parts}
    parent=io.sha(HERE/'FILES.json')
    io.write(LOCAL/'FILES.json',dict(parent=parent,files=files))
    print(len(files),io.sha(LOCAL/'FILES.json'))


if __name__=='__main__':run()
