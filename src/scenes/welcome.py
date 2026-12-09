from scenes.story_scene import StoryScene


QUESTIONS = {
    '00000027': ('제1번 문제', 'KENTECH가 있는 도시는 어디일까요?', ['나주', '대전', '포항'], 0, 34),
    '00000028': ('제2번 문제', '세상에서 가장 뜨거운 과일은?', ['수박', '천도복숭아', '귤'], 1, 33),
    '00000029': ('제3번 문제', '빈칸에 들어갈 수는? 1, 11, 21, 1211, 111221, ( )', ['1112221', '312211', '122111'], 1, 33),
}



class WelcomeScene(StoryScene):
    script = "welcome.json"
    questions = QUESTIONS
