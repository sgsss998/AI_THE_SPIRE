from . import source,verify,core_entry

def run():
    data=verify.run();io=source.campaign;p=source.HERE
    files={str(f.relative_to(p)):io.sha(f) for f in sorted(p.rglob('*'))
           if f.is_file() and '__pycache__' not in f.parts and f!=p/'FILES.json'}
    dependencies={}
    for rel in ('registered_paid_removals/FILES.json','registered_wheel_removal/FILES.json','registered_wheel_removal/peer.py',
        'registered_wheel_removal/WheelTrace.java','registered_wheel_removal/ORIGINAL_RULES.json','event_deck_selection/EventPosition.java'):
        dependencies['development_pairs/'+rel]=io.sha(p.parent/rel)
    io.write(p/'FILES.json',dict(signature=data['signature'],parent=data['parent'],wheel=data['wheel'],geometry=[3652,224],core_geometry=[3430,224],
            interface=core_entry.__name__+'.wrap',files=files,dependencies=dependencies))
    print(len(files),io.sha(p/'FILES.json'),flush=True)
if __name__=='__main__':run()
