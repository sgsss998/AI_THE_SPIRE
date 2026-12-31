import unittest
from dataclasses import replace
from .source import jobs,replay,step,legal,choices
from .verify import MODULE,projected
from . import audit
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError

class HandBelt(unittest.TestCase):
    def test_source_queue_rejects_wrong_target_or_timing(self):
        for case,g,j in jobs():
            with self.subTest(seed=j['seed']):
                n=case['partial_menus'][0]['index'];e,s,f=replay(MODULE,j,g['actions'][:n]);old=f
                a=70 if j['seed']==4000064 else 80
                with self.assertRaises(UnverifiedSemanticsError):
                    s.step(75 if a==70 else 85,frame_id=f.frame_id,action_version=f.action_version)
                chosen=step(s,f,111);after=step(s,chosen,a)
                with self.assertRaises(StaleFrameError):step(s,chosen,a)
                self.assertFalse(audit.transition(chosen,a,after))
                for column in (17,28,991,994,1253,1441,2684,3174):
                    b=list(after.state.vector);b[column]+=1
                    invalid=replace(after,state=replace(after.state,vector=tuple(b)))
                    self.assertTrue(audit.transition(chosen,a,invalid),column)
                self.assertEqual(legal(after),[110,172,179])
                undone=step(s,after,179)
                self.assertEqual(legal(undone),[110,111]);self.assertEqual(e._remaining_menu.layout.selected,())
                self.assertEqual(projected(e,undone)['hand'],list(e._remaining_menu.objects[0]))
                next_card=step(s,undone,110);replaced=step(s,next_card,110)
                self.assertEqual(e._remaining_menu.layout.selected,(1,))
                confirmation=step(s,replaced,172)
                self.assertNotEqual(confirmation.page,choices.HAND_PAGE)
                self.assertFalse(any(confirmation.state.vector[3173:3223]))
                if a==70:self.assertEqual(confirmation.state.vector[991],5)
                else:self.assertEqual(choices.cards(e)[2][0][0],audit.choices.ENUM['CardId']['SURVIVOR']+1)

if __name__=='__main__':unittest.main()
