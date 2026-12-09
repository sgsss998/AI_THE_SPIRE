"""Original menus, exact bottle RNG and independent negative examples."""
from dataclasses import replace
from unittest import TestCase
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError
from ...shop_range.followup import effects
from ...wall.verify import legal,step
from . import context as c, candidate, audit


class RewardBottles(TestCase):
    def test_same_original_bottles_on_both_screens(self):
        for name in ('brew-card','brew-reward'):
            raw=c.campaign.read(c.HERE/('ORIGINAL_'+name+'.json'))
            state=raw['witnesses'];before,after,thrown=state[-3:]
            self.assertEqual(before['belt'],[['EntropicBrew',True,True],['Potion Slot',False,False]])
            self.assertEqual(after['belt'],[['Regen Potion',False,True],['EssenceOfSteel',False,True]])
            self.assertEqual(thrown['belt'][0],['Potion Slot',False,False])
            for key in ('options','rows','cards','hp','max','gold','screen'):
                self.assertEqual(before[key],after[key]);self.assertEqual(after[key],thrown[key])
            self.assertEqual(raw['captured_rng'][-1].split('\t')[1:4],['7810737140336629066','10737665355169806658','18'])
        original=c.campaign.read(c.HERE/'ORIGINAL_fairy.json')['witnesses']
        self.assertEqual(original[0]['belt'],[['FairyPotion',False,True],['Explosive Potion',False,True]])
        self.assertEqual(original[1]['belt'],[['Potion Slot',False,False],['Explosive Potion',False,True]])
        original=c.campaign.read(c.HERE/'ORIGINAL_juice.json')['witnesses']
        self.assertEqual(original[0]['belt'],[['SmokeBomb',False,True],['Fruit Juice',True,True]])
        self.assertEqual([original[1][k]-original[0][k] for k in ('hp','max','gold')],[5,5,0])

    def test_physical_row_and_mask_guards(self):
        rt=next(x for x in c.routes() if x['seed']==2000029 and x['index']==189)
        ed=candidate.wrap(c.base);engine,owner,prior=c.at(rt,ed)
        self.assertEqual(legal(prior),[70,105,110,111,112,177])
        with self.assertRaises(UnverifiedSemanticsError):step(owner,prior,71)
        new=step(owner,prior,70);before=prior.state.vector;after=new.state.vector
        self.assertEqual(audit.physical_rewards(before),audit.physical_rewards(after))
        self.assertEqual(effects.reader().streams(engine._source._env)[0],(7810737140336629066,10737665355169806658,18))
        with self.assertRaises(StaleFrameError):step(owner,prior,70)
        v=list(after);v[323]=0
        wrong=replace(new,state=replace(new.state,vector=tuple(v)))
        self.assertIn('reward_changed_with_belt',[x['kind'] for x in ed.checks.audit_transition(prior,70,wrong)])
