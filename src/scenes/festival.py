from scenes.story_scene import StoryScene


class FestivalScene(StoryScene):
    def __init__(self, app):
        self.script = f"festival_{app.state['festival_emotion']}.json"
        super().__init__(app)
