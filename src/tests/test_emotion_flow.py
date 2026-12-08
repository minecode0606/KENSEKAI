import os
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
import pygame
from emotion.detector import EmotionDetector, dominant
from main import Game


class EmotionFlowTests(unittest.TestCase):
    def setUp(self):
        self.app = Game()
        self.app.new_game(camera=False)
        self.app.detector = EmotionDetector(enabled=True)
        self.app.detector.status = 'ready'

    def tearDown(self):
        self.app.stop_camera()
        pygame.quit()

    def test_mapping_and_sampling_boundaries(self):
        detector = self.app.detector
        detector.record('Happiness', .99)
        self.assertEqual(detector.snapshot(), {})
        detector.resume()
        for label in ('Happiness', 'Surprise', 'Sadness', 'Contempt', 'Fear', 'Anger'):
            detector.record(label, .9)
        detector.record('Neutral', .9)
        detector.record('Anger', .1)
        self.assertEqual(detector.snapshot(), {'happy': 2, 'sad': 2, 'anxious': 2})
        detector.pause()
        detector.record('Fear', .9)
        self.assertEqual(sum(detector.snapshot().values()), 6)

    def test_story_boundaries(self):
        scene = self.app.scene
        for node, active in [('00000026', False), ('00000027', True), ('00000030', True), ('00000031', False)]:
            scene.story.current_id = node
            scene.enter_node()
            self.assertEqual(self.app.detector.active, active)
        self.app.change_scene('club_interview')
        scene = self.app.scene
        for node, active in [('00000691', False), ('00000692', True), ('00000850', True), ('00000851', False)]:
            scene.story.current_id = node
            scene.enter_node()
            self.assertEqual(self.app.detector.active, active)

    def test_branch_retake_does_not_change_overall_counts(self):
        detector = self.app.detector
        detector.resume()
        for _ in range(3): detector.record('Happiness', .9)
        self.app.select_route('campus_tour_emotion', 'campus_tour')
        scene = self.app.scene
        self.assertEqual(scene.route, 'happy')
        scene.start_retake()
        for _ in range(3): detector.record('Fear', .9)
        scene.update(5.0)
        self.assertEqual(scene.retake_route, 'anxious')
        self.assertEqual(detector.snapshot(overall=True), {'happy': 3})
        scene.draw(self.app.renderer, (0, 0))
        scene.choose(scene.retake_route, 'remeasure')
        self.assertEqual(self.app.state['campus_tour_emotion'], 'anxious')
        self.assertEqual(self.app.state['emotion_counts']['campus_tour_emotion'], {'anxious': 3})
        self.assertEqual(dominant(detector.snapshot(overall=True)), 'happy')

    def test_manual_fallback_and_opt_out(self):
        self.app.select_route('festival_emotion', 'festival')
        scene = self.app.scene
        self.assertIsNone(scene.route)
        scene.draw(self.app.renderer, (0, 0))
        scene.start_retake()
        self.app.disable_camera()
        self.assertFalse(scene.measuring)
        scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_2))
        self.assertEqual(self.app.state['festival_emotion'], 'sad')

    def test_ending_preview_and_choice_between_cumulative_and_retake(self):
        for do_retake, expected_source, expected_route in (
            (False, 'camera', 'happy'),
            (True, 'camera', 'happy'),
            (True, 'remeasure', 'anxious'),
        ):
            with self.subTest(retake=do_retake, source=expected_source):
                detector = EmotionDetector(enabled=True)
                detector.status = 'ready'
                self.app.detector = detector
                detector.resume()
                for _ in range(4):
                    detector.record('Happiness', .9)
                detector.reset_stage()
                for _ in range(3):
                    detector.record('Sadness', .9)
                detector.reset_stage(active=False)
                preview_color = (40, 120, 200)
                detector.preview = (4, 3, bytes(preview_color) * 12)

                self.app.state['festival_emotion'] = 'sad'
                self.app.change_scene('festival')
                festival = self.app.scene
                festival.story.current_id = festival.story.nodes[-1]['ID']
                festival.enter_node(reveal=True)
                festival.advance()

                branch = self.app.scene
                self.assertEqual(branch.counts, {'happy': 4, 'sad': 3})
                self.assertEqual(branch.route, 'happy')
                self.assertFalse(detector.active)
                branch.draw(self.app.renderer, (0, 0))
                self.assertEqual(self.app.renderer.surface.get_at((380, 417))[:3], preview_color)

                if do_retake:
                    branch.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r))
                    for _ in range(3):
                        detector.record('Anger', .35)
                    branch.update(branch.RETAKE_SECONDS)
                    self.assertEqual(branch.retake_route, 'anxious')
                    self.assertEqual(detector.snapshot(overall=True), {'happy': 4, 'sad': 3})

                button = branch.ORIGINAL if do_retake and expected_source == 'camera' else branch.USE
                branch.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=button.center))
                self.assertEqual(self.app.scene_name, 'ending')
                self.assertEqual(self.app.scene.script, f'ending_{expected_route}.json')
                self.assertEqual(self.app.state['route_sources']['final_emotion'], expected_source)
                self.assertTrue(detector.stop_flag.is_set())


if __name__ == '__main__':
    unittest.main()
