from . import source,verify,core_entry

def run():
    out=verify.run();io=source.campaign;p=source.HERE
    files={str(k.relative_to(p)):io.sha(k) for k in sorted(p.rglob('*')) if k.is_file() and '__pycache__' not in k.parts and k!=p/'FILES.json'}
    deps={k:io.sha(io.HERE/k) for k in (*core_entry.FILES,'development_pairs/event_deck_selection/EventPosition.java','development_pairs/registered_eight_grids/CASE_4556.json')}
    io.write(p/'FILES.json',dict(signature=out['signature'],parent=out['parent'],geometry=[3652,224],core_geometry=[3430,224],
          interface=core_entry.__name__+'.wrap',files=files,dependencies=deps))
    print(len(files),len(deps),io.sha(p/'FILES.json'))
if __name__=='__main__':run()
