from scenes.story_scene import StoryScene


# TODO: Replace these sample questions with the real exam.
QUESTIONS = {
    '00000027': ('제1번 문제', '전기 에너지 1 kWh는 몇 Wh인가요?', ['100 Wh', '1,000 Wh', '10,000 Wh'], 1, 34),
    '00000028': ('제2번 문제', '전압이 12 V, 전류가 2 A일 때 전력은?', ['6 W', '14 W', '24 W'], 2, 33),
    '00000029': ('제3번 문제', '다음 중 재생에너지에 해당하는 것은?', ['태양광 에너지', '석탄', '천연가스'], 0, 33),
}



class WelcomeScene(StoryScene):
    script = "welcome.json"
    questions = QUESTIONS
