# KENSEKAI

### 어쩌다 켄텍에 입학했는데 연구도 대외활동도 만렙을 찍어버린 건에 대하여 \~엣, 연애까지도?!?!\~
*I Somehow Got Into KENTECH and Maxed Out Research and Campus Life \~Eh, Even Romance?!?!\~*

A visual novel set at KENTECH (Korea Institute of Energy Technology) where the story changes based on the facial expressions your webcam reads.

> The game is in Korean.

<p align="center">
  <img src="assets/title.png" alt="KENSEKAI title screen" width="100%">
</p>

## Emotion System

The game reads your facial expressions through the webcam and classifies them as **Joy**, **Sadness** or **Anxiety**.

| Emotion | Detected expressions |
|---|---|
| Joy | Happiness, Surprise |
| Sadness | Sadness, Contempt |
| Anxiety | Fear, Anger |

- The emotion detected most during the **entrance exam** decides which seniors guide you on the **campus tour**.
- The emotion detected most during the **student club union interview** decides your story at the **"Hwanwonje" festival**.
- The **ending** is decided by the emotion detected most across the whole game.
- On each branch screen you can check the result and, if you don't like it, measure your expression again for 5 seconds.
- If there aren't enough samples or there's a tie, you pick the emotion yourself.

## Characters

| | Name | Emotion | Profile |
|:---:|---|:---:|---|
| <img src="assets/character/han_seo_yoon/greeting.png" width="110"> | **Han Seoyun** | Joy | Graduate student in the Energy AI Lab. A bright, intelligent senior |
| <img src="assets/character/jung_so_eun/greeting.png" width="110"> | **Jung Soeun** | Joy | Vocalist of the band club Bandi. A born performer who lights up every room |
| <img src="assets/character/yoon_ha_ram/greeting.png" width="110"> | **Yoon Haram** | Sadness | Photography and art club. A quiet soul who sees the world through photos and drawings |
| <img src="assets/character/namgung_rin/greeting.png" width="110"> | **Namgung Rin** | Sadness | Actor in the theater club. Mysterious, and rarely shows her feelings off stage |
| <img src="assets/character/park_ji_an/greeting.png" width="110"> | **Park Jian** | Anxiety | Algorithm study group. A planning addict who keeps three planners |
| <img src="assets/character/moon_ga_eul/greeting.png" width="110"> | **Moon Gaeul** | Anxiety | Undergraduate researcher in the Hydrogen Energy Lab. A worrier who stays calmest in a crisis |

## Installation and Running

### macOS (Apple Silicon)

The disk image is built for Apple Silicon Macs running macOS 14 or later. The local build is `dist/KENSEKAI-macOS-arm64.dmg`.

1. Open `KENSEKAI-macOS-arm64.dmg`.
2. Drag `KENSEKAI.app` into `Applications`.
3. Open KENSEKAI from `Applications`.

The app includes Python and the emotion recognition model. This test build is not notarized, so macOS may show a security warning.

### Run from source

Python 3.11 is recommended. All required packages are listed in `requirements.txt`.

```bash
git clone https://github.com/minecode0606/KENSEKAI.git
cd KENSEKAI
pip install -r requirements.txt
python src/main.py
```

If you have more than one webcam, choose which one to use:

```bash
python src/main.py --camera 1
```

## Controls

| Key | Action |
|---|---|
| Space / Enter / → / Click | Next line |
| ← / Backspace | Previous line |
| 1 – 4 | Pick a choice |
| R | Measure your expression again (on the branch screen) |
| F8 | Turn the camera off |
| ESC | Return to the title screen |

## Playing Without a Camera

Choose **Manual Mode** (2 or Enter) on the title screen to play without a camera. At each emotion branch you pick the emotion yourself. If you started in camera mode, you can switch the camera off at any time with F8.

## Privacy

Camera video is used only to detect emotions. It is **never saved or sent anywhere**; all emotion recognition runs on your own computer.

## Project Structure

```
KENSEKAI/
├─ assets/
│  ├─ background/   Background images
│  ├─ character/    Character images (5 expressions each)
│  ├─ fonts/        Pretendard font
│  ├─ prompt/       Dialogue box images
│  └─ script/       Story scripts (JSON)
└─ src/
   ├─ main.py       Entry point and scene switching
   ├─ config.py     Settings such as screen size and text speed
   ├─ engine/       Rendering (renderer) and story playback (story)
   ├─ emotion/      Webcam emotion detection (detector)
   ├─ scenes/       Title, story, emotion branch and ending screens
   ├─ minigames/    Festival booth minigame
   └─ tests/        Script and emotion flow tests
```

## Script Format

Story scripts are JSON files in `assets/script/`. Each line of dialogue is one object.

```json
{
  "ID": "00000010",
  "text": "반가워요! 저는 에너지 AI 연구실 대학원생 한서윤이라고 해요.",
  "role": "한서윤",
  "character_figure": "assets/character/han_seo_yoon/happy.png",
  "background": "assets/background/classroom.jpeg",
  "next": "00000011",
  "before": "00000009"
}
```

| Field | Description |
|---|---|
| `ID` | 8-digit line ID (must be unique within a file) |
| `text` | The line itself |
| `role` | The speaker. `내레이션` (narration), `시스템` (system) and `선택지` (choice) use a different dialogue box |
| `character_figure` | Path to the character image (`null` for none) |
| `background` | Path to the background image |
| `next` | ID of the next line. A list like `["ID1", "ID2"]` for choices, `null` for the last line |
| `choice_variable`, `choice_values` | Variable and values that store the player's choice (optional) |
| `event` | Special effects such as `booth_minigame`, `fade_out`, `conditional_branch` (optional) |

**Adding a new scene:** create a JSON file in `assets/script/`, add a scene file to `src/scenes/` like the one below, and register it in `self.scenes` in `src/main.py`.

```python
from scenes.story_scene import StoryScene

class MyScene(StoryScene):
    script = 'my_scene.json'
```

## Credits

- **Emotion recognition model:** [EmotiEffLib](https://github.com/sb-ai-lab/EmotiEffLib) (Apache License 2.0)
- **Font:** [Pretendard](https://github.com/orioncactus/pretendard) (SIL Open Font License 1.1)
- **Character art:** Generated with ChatGPT
- **Backgrounds:** Photos taken inside the KENTECH campus

## Authors
- [minecode0606](https://github.com/minecode0606)
- [dongy2on](https://github.com/dongy2on)
