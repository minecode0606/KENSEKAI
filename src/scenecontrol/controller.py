class Controller:
    def __init__(self):
        self.scene = None
        self.player_name = ""
    def change(self, scene):
        self.scene = scene