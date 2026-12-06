"""Verify retained source findings, natural ends, original receipts and encoded queue counterexamples."""
from collections import Counter
import gzip,io as ios,json,unittest
from . import source,edition,pairs,adjudicate
from .test_registered import OriginalPairSensitivity

def run():
    p=source.HERE;io=source.campaign;sig=edition.interface_signature().state_sha256;reports=[];model=[]
    test=unittest.TextTestRunner(stream=ios.StringIO()).run(unittest.defaultTestLoader.loadTestsFromTestCase(OriginalPairSensitivity))
    assert test.wasSuccessful() and test.testsRun==6
    for i in source.CASES:
        doc=source.verify_registered(i);natural=io.read(p/f'NATURAL_{i}.json');branch=io.read(p/f'BRANCH_{i}.json')
        job,r,file=source.inputs(i);route=p/f'ROUTE_{i}.json.gz';correct=json.load(gzip.open(route,'rt'))
        assert sig==natural['signature']==branch['signature'] and branch['source']==io.sha(p/f'SOURCE_{i}.json')
        assert correct['actions']==r['actions'] and correct['reason']==r['reason']=='loss' and correct['engine_floor']==r['engine_floor']
        assert natural['archived']==io.sha(file) and natural['new']==io.sha(route) and natural['repeat']['matched']
        assert correct['first_semantic'] is None and not correct['semantic_counts'] and correct['incomplete_action_sets']==0
        assert list(branch['first_deltas'])==list(branch['next_deltas'])==[3174] and len(set(branch['negative']))==12
        assert branch['drink'][0]['S']==branch['drop'][0]['S'] and all(branch['drink'][j]['S']!=branch['drop'][j]['S'] for j in (1,2))
        model.append(dict(index=i,steps=len(correct['actions']),floor=correct['engine_floor'],gaps=natural['gaps'],previous=doc['old'],negative=len(branch['negative'])))
    for folder in ('native_4985','native_5562','full_4985'):
        i=int(folder.split('_')[-1]);a=io.read(p/f'TRAJECTORY_{folder}.json')
        direct=pairs.validate(i,folder);assert json.loads(json.dumps(direct))==io.read(p/f'PAIR_{folder}.json')
        assert sig==direct['signature']==a['signature']
        reasons=adjudicate.run(folder)
        assert len(reasons['unresolved'])==0
        assert len(reasons['classified'])==sum(len(x['fields']) for x in a['differences'])
        if folder!='native_4985':
            assert a['terminal'] and direct['status']=='natural_terminal' and a['models']==next(k['steps'] for k in model if k['index']==i)
        reports.append(dict(folder=folder,inputs=a['original_inputs'],model=a['models'],terminal=a['terminal'],floor=direct['floor'],raw_groups=a['comparisons'],
                    raw_difference_frames=len(a['differences']),physical_hand_menus=len(a['controlled_hand_positions']),bridges=len(a['extra']),
                    direct_potion_decisions=len(direct['direct_decisions']),raw_classes=reasons['counts'],unclassified=len(reasons['unresolved'])))
    report=dict(signature=sig,parent=source.previous.interface_signature().state_sha256,registered=model,originals=reports,tests=test.testsRun,negative_steps=24)
    io.write(p/'SUMMARY.json',report);return report
if __name__=='__main__':print(run())
