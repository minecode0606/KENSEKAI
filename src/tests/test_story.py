import itertools
import unittest
from pathlib import Path
from engine.story import StoryPlayer
from emotion.detector import EmotionDetector, dominant, ROUTES

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / 'assets/script'


class StoryTests(unittest.TestCase):
    def test_assets_and_graph(self):
        ids = set()
        files = sorted(path for path in SCRIPT.glob('*.json') if path.name != 'example.json')
        self.assertEqual(len(files), 11)
        for path in files:
            player = StoryPlayer(path)
            self.assertFalse(ids.intersection(player.index), path.name)
            ids.update(player.index)
            visited, visiting = set(), set()
            def visit(key):
                self.assertNotIn(key, visiting, f'Cycle: {path.name} {key}')
                if key in visited:
                    return
                visiting.add(key)
                node = player.index[key]
                for field in ('background','character_figure','dialogue_box'):
                    value = node.get(field)
                    if value and value != 'name_tag':
                        self.assertTrue((ROOT/value).is_file(), value)
                targets = node['next']
                targets = targets if isinstance(targets,list) else [targets] if targets else []
                if node.get('timeout_next'):
                    targets = targets + [node['timeout_next']]
                if node.get('condition_next'):
                    self.assertEqual(set(node['condition_next'].values()),set(node['next']))
                if node['role'] == '선택지':
                    self.assertEqual(len(node['text'].splitlines()), len(node['next']))
                    if node.get('choice_values'):
                        self.assertEqual(len(node['choice_values']), len(node['next']))
                for dest in targets:
                    self.assertIn(dest,player.index)
                    visit(dest)
                visiting.remove(key)
                visited.add(key)
            visit(player.current_id)
            self.assertEqual(visited,set(player.index), f'Unreachable: {path.name}')
        self.assertEqual(len(ids),2324)

    def walk(self, name, state, strategy=0, timeout=False):
        p = StoryPlayer(SCRIPT / (name+'.json'), state=state)
        seen = set()
        while not p.finished:
            node = p.current
            self.assertNotIn(p.current_id,seen)
            seen.add(p.current_id)
            if node['role'] == '선택지':
                if timeout and node.get('timeout_next'):
                    p.advance(timeout=True)
                else:
                    p.advance(choice=strategy % len(node['next']))
            else:
                p.advance()
        return seen

    def test_all_emotion_routes(self):
        for campus, festival, ending in itertools.product(ROUTES, repeat=3):
            for choice, timeout in itertools.product(range(3), (False,True)):
                state = {'campus_tour_emotion':campus,'festival_emotion':festival,'final_emotion':ending,'selected_character':None}
                for script in ('welcome',f'campus_tour_{campus}','club_interview',f'festival_{festival}',f'ending_{ending}'):
                    seen = self.walk(script,state,choice,timeout)
                    if script == 'club_interview':
                        self.assertEqual('00000801' in seen,timeout)
                if ending == 'sad':
                    pairs = {'happy':('han_seo_yoon','jung_so_eun'),'sad':('yoon_ha_ram','namgung_rin'),'anxious':('park_ji_an','moon_ga_eul')}
                    self.assertEqual(state['selected_character'],pairs[festival][choice%2])

    def test_choice_rollback(self):
        s = {'selected_character':None}
        p = StoryPlayer(SCRIPT/'ending_sad.json', '00001935', s)
        p.advance(choice=1)
        self.assertEqual(s['selected_character'],'jung_so_eun')
        p.back()
        self.assertIsNone(s['selected_character'])
        p.advance(choice=0)
        self.assertEqual(s['selected_character'],'han_seo_yoon')

    def test_emotion(self):
        d = EmotionDetector()
        d.resume()
        for label, score in [('Happiness',.9),('Happiness',.8),('Sadness',.30),('Happiness',.95),('Fear',.29),('Neutral',.95)]:
            d.record(label,score)
        self.assertEqual(dominant(d.snapshot()),'happy')
        self.assertEqual(sum(d.snapshot().values()),4)
        d.reset_stage()
        self.assertEqual(d.snapshot(),{})
        for _ in range(5):
            d.record('Fear',.9)
        self.assertEqual(dominant(d.snapshot()),'anxious')
        self.assertEqual(dominant(d.snapshot(overall=True)),'anxious')
        d.pause()
        d.record('Sadness',1)
        self.assertEqual(sum(d.snapshot().values()),5)
        self.assertIsNone(dominant({'happy':2,'sad':2}))
        self.assertIsNone(dominant({'happy':1}))


if __name__ == '__main__':
    unittest.main()
