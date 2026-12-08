from scenes.story_scene import StoryScene


class EndingScene(StoryScene):
    def __init__(self, app):
        self.script = f"ending_{app.state['final_emotion']}.json"
        super().__init__(app)
