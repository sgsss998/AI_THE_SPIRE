from . import source,verify,core_entry

def run():
    result=verify.run();p=source.HERE;io=source.campaign
    files={str(path.relative_to(p)):io.sha(path) for path in sorted(p.rglob('*')) if path.is_file() and '__pycache__' not in path.parts and path!=p/'FILES.json'}
    dependencies={str(path.relative_to(io.HERE.parent.parent)):io.sha(path) for path in [
        *(io.HERE/rel for rel in core_entry.FILES),
        io.HERE/'development_pairs/joint_discovery_replay/FILES.json',
        io.HERE/'development_pairs/development_census/CENSUS_8600.json',
        io.HERE/'development_pairs/registered_event_followups/natural_original/FILES.json',
        io.HERE/'development_pairs/registered_event_followups/natural_original/driver.py',
        io.HERE/'development_pairs/registered_event_followups/natural_original/original.py',
        io.HERE/'development_pairs/registered_event_followups/natural_original/RetailHand.java',
        io.HERE/'development_pairs/registered_event_followups/natural_original/proof.py',
        io.HERE/'selection_inventory/belt.py',
        io.HERE/'selection_inventory/card_potions/session.py',
        io.HERE/'selection_inventory/remaining_belt/session.py',
        io.HERE.parent.parent/'vendor/sts_lightspeed/include/combat/ActionQueue.h',
        io.HERE.parent.parent/'vendor/sts_lightspeed/src/env/Env.cpp',
        io.HERE.parent.parent/'vendor/sts_lightspeed/src/combat/BattleContext.cpp',
        source.census.FOLDER/'manifest.json',*(source.inputs(i)[2] for i in source.CASES)]}
    io.write(p/'FILES.json',dict(signature=result['signature'],parent=result['parent'],geometry=[3652,224],core_geometry=[3430,224],
        interface=core_entry.__name__+'.wrap',files=files,dependencies=dependencies))
    print('sealed',len(files),io.sha(p/'FILES.json'),flush=True)
if __name__=='__main__':run()
