"""Compare the eleven original inputs and the first seven-slot menu against the candidate."""
import gzip,json,sys
from pathlib import Path
from types import SimpleNamespace as NS
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_child_split_lifecycle import paired as child
from ...seven_runner import native_menu
from ...deep_state.reptomancer_seven.audit import bodies
from . import candidate
HERE=Path(__file__).resolve().parent
def run(slot=-1):
    c=json.loads((HERE/'CASE_282.json').read_bytes())
    packed=json.load(gzip.open(HERE/'BASELINE_282.json.gz'))
    d=child.source.survey.campaign
    native=HERE/('RETAIL_282.json.gz' if slot<0 else f'RETAIL_TARGET_{slot}.json.gz')
    aid={0:10,2:30,3:40,6:203}.get(slot)
    def read(path):
        if path.name.startswith('ORIGINAL_'):return json.load(gzip.open(native))
        if path.name=='SOURCE_52.json':return {'cases':[{'index':282}]}
        return d.read(path)
    def sha(path):return d.sha(native if path.name.startswith('ORIGINAL_') else path)
    def write(_path,doc):
        d.write(HERE/('PAIRED_282.json' if slot<0 else f'PAIRED_TARGET_{slot}.json'),doc)
        print('DIFFERENCES',[(r['step'],r['differences'],r['gaps']) for r in doc['rows'] if r['differences'] or r['gaps']],flush=True)
    io=NS(read=read,sha=sha,write=write)
    dep=NS(HERE=HERE,survey=NS(HERE=HERE,campaign=io),replay=child.source.replay,step=child.source.step,session=child.source.session,capture=NS(recover=lambda _:packed['actions']))
    with candidate.geometry.for_runtime(candidate):extra_at=candidate.geometry.describe(candidate.interface_signature()).extra_at
    def compare(engine,f,row):
        actors=row['wire']['game_state']['combat_state']['monsters']
        if len(actors)==7:
            if int(f.state.vector[1770])!=7:return {'positions':int(f.state.vector[1770])}
            physical=bodies(f,extra_at)
            def menu(wire):return sorted(native_menu.expanded(k)[0] for k in child.old.menu(native_menu.fold(wire)))
            session=NS(**dict(vars(child.old.session),ROWS=lambda _:physical))
            result=bind(child.old.compare,session=session,menu=menu)(engine,f,row)
            for i,(z,m) in enumerate(zip(physical,actors,strict=True)):
                if tuple(z[8:10])!=((m['move_adjusted_damage'],m['move_hits']) if m['move_adjusted_damage']>=0 else (0,0)):
                    result.setdefault('all_damage_hits',[]).append(i)
        else:
            result=child.old.compare(engine,f,row)
        snap=child.old.source.snapshot(engine,f)
        for name,group in zip(('hand','discard','draw','exhaust'),[*snap['piles'][:3],snap['exhaust']],strict=True):
            if name=='hand' and row['screen']=='HAND_SELECT':
                group=[card for i,card in enumerate(group) if i not in engine._raw.hand_order.selected]
            native_costs=[card[3] for card in row[name]]
            model_costs=[card[4] for card in group]
            if native_costs!=model_costs:result[name+'_costs']=[model_costs,native_costs]
        belt=[child.old.cards.paired.source.POTIONS.get(k,'Potion Slot') if k else 'Potion Slot' for k in f.state.vector[17:17+int(f.state.vector[16])]]
        if row['belt']!=belt:result['belt']=[belt,row['belt']]
        return result
    cmp=NS(source=child.old.source,compare=compare)
    if aid is not None:
        doc=json.load(gzip.open(native));before,after=doc['rows'][-2:]
        assert before['command']==f'play 1 {slot}' and before['hand'][0][0]=='Strike_G' and before['hand'][0][2]==after['discard'][-1][2]
        changes=[b['current_hp']-a['current_hp'] for b,a in zip(before['actors'],after['actors'],strict=True)]
        assert changes[slot]==6 and sum(changes)==6 and changes.count(0)==6
    bind(child.test,source=dep,candidate=candidate,old=cmp)('282-retail' if aid is None else f'282-retail_{aid}')
if __name__=='__main__':
    for slot in map(int,sys.argv[1:]) if len(sys.argv)>1 else (-1,):run(slot)
