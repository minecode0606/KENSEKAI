from scenes.story_scene import StoryScene


class CampusTourScene(StoryScene):
    def __init__(self, app):
        self.script = f"campus_tour_{app.state['campus_tour_emotion']}.json"
        super().__init__(app)
