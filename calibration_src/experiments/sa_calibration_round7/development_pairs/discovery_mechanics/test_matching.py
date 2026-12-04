from unittest import TestCase
from . import survey,board_original
from ...background_native.offscreen_probe import RETAIL
from ... import campaign

class MatchRelics(TestCase):
    def test_recorded_originals_and_each_physical_pair(self):
        total=0
        for i in (654,1073,1143,1363,1562,1585,1620):
            start=campaign.read(survey.HERE/f'MATCH_START_{i}.json')
            original=campaign.read(survey.HERE/f'RETAIL_MATCH_{i}.json')
            model=campaign.read(survey.HERE/f'MATCH_PAIRS_{i}.json')
            self.assertEqual(original['source'],RETAIL)
            self.assertEqual(original['seed'],model['job']['seed'])
            rows=original['rows']
            self.assertEqual(rows[0]['options'],['continue'])
            self.assertTrue(all(original['comparison'].values()))
            self.assertEqual(original['comparison']['remaining_tiles'],10)
            self.assertEqual(original['comparison']['attempts'],4)
            if any(start['belt']):
                self.assertEqual(rows[0]['sent'],'potion discard 0')
                self.assertEqual(rows[0]['belt'][0][1:],[False,True])
            pairs=model['pairs']; self.assertEqual(len(pairs),132)
            self.assertEqual({(x,y) for x,y,hit in pairs},{(x,y) for x in range(12) for y in range(12) if x!=y})
            for x,y,hit in pairs:self.assertEqual(hit,start['layout'][x]==start['layout'][y])
            self.assertTrue(model['exit_to_map'])
            total+=len(pairs)
        self.assertEqual(total,924)
