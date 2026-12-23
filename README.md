<p align="center">
  <img src="docs/banner.png" alt="App Tutorial Video: how-to videos for any app, in any language, from redrawn phone screens. Shows the same app screen in English, Arabic and Japanese." width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3-35d0a5?style=flat-square&labelColor=14191c&logo=python&logoColor=white" alt="Python 3">
  <img src="https://img.shields.io/badge/video-1080x1920-35d0a5?style=flat-square&labelColor=14191c" alt="1080 by 1920 video">
  <img src="https://img.shields.io/badge/works%20as-a%20Claude%20skill-35d0a5?style=flat-square&labelColor=14191c" alt="Works as a Claude skill">
</p>

<p align="center">
  <a href="#quick-start"><b>Quick start</b></a> &nbsp;·&nbsp;
  <a href="#make-your-own"><b>Make your own</b></a> &nbsp;·&nbsp;
  <a href="#use-it-with-claude"><b>Use it with Claude</b></a> &nbsp;·&nbsp;
  <a href="SKILL.md"><b>All options</b></a>
</p>

<br>

Draw your app's screens once and write the steps. One command makes a finished vertical video with taps, highlights, your voiceover and word-by-word subtitles. Run it again for the next language.

<p align="center">
  <img src="docs/demo.gif" alt="The same tutorial playing in English, Arabic and Japanese, side by side" width="792">
</p>
<p align="center"><sub>One project, three languages. In Arabic the whole screen mirrors, and the highlight follows the button.</sub></p>

## Why redraw the screens?

| 🌍 Translate everything | 🔒 Keep data private | ✏️ Update in minutes |
|:--|:--|:--|
| Every word on the screen changes, not only the subtitles. | No real names, emails or card numbers from a screen recording. | A button was renamed? Change one line and make the video again. |

## What you get

- **Your brand:** name, colors, logo, font, intro and outro
- **Many languages:** including right-to-left ones, and ones without spaces between words
- **Highlights that stay in place** when a translation is longer or shorter
- **Automatic voice timing:** one recording is split into lines at the pauses
- **Real app moments:** typing, scrolling, taps and screen changes
- **A safety check** for missing translations, cut-off text and possible private data
- **Subtitles as a file:** an `.srt` next to every video

## Quick start

You need Python 3, [ffmpeg](https://ffmpeg.org), and a font for each language, such as [Inter](https://rsms.me/inter/) or [Noto Sans](https://fonts.google.com/noto).

```bash
pip install -r requirements.txt
playwright install chromium

python3 scripts/tutor.py check  example       # look for problems
python3 scripts/tutor.py stills example en    # one picture per scene
python3 scripts/tutor.py video  example en    # example/out/add-habit-en.mp4
```

On Windows, write `python` instead of `python3`.

Two examples are included, both for invented apps. They have no voiceover, so you only hear sound effects.

| Folder | App | Languages |
|:--|:--|:--|
| `example` | Habit list | `en` `es` `ar` `ja` |
| `example-payments` | Sending money | `en` `ru` `uz` |

## Make your own

Copy the `example` folder and change four things:

| | File | What goes in it |
|:-:|:--|:--|
| **1** | `tutorial.json` | Your brand and the list of scenes |
| **2** | `screens/*.html` | Each app screen, with texts written as `{{key}}` |
| **3** | `strings/en.json` | All texts, one file per language |
| **4** | `voice/en.mp3` | Optional: your voice, with a short pause after every line |

Then run `check`, look at the `stills`, and make the `video`.

<details>
<summary><b>What a scene looks like</b></summary>
<br>

```json
{
  "screen": "home",
  "line": "open",
  "step": "add",
  "highlight": "#plus",
  "tap": "#plus"
}
```

This shows `screens/home.html`, says the line `open`, shows the step title `add`, then highlights and taps the plus button. Typing, scrolling and moving highlights are described in [SKILL.md](SKILL.md).

</details>

<details>
<summary><b>What is in this folder</b></summary>
<br>

```text
SKILL.md            instructions for Claude, and all options
scripts/tutor.py    the tool
example/            habit app: English, Spanish, Arabic, Japanese
example-payments/   payments app: English, Russian, Uzbek
docs/               pictures for this page
```

</details>

## Use it with Claude

Add this folder as a skill (in Claude Code: `~/.claude/skills/app-tutorial-video`), then ask:

> Make a tutorial that shows how to reset a password in our app. English and Spanish. Here are the screenshots.

Claude can help draw the screens, write the script and translate it. You approve the words before the video is made. The tool also works without any AI.

## Good to know

- Ask a native speaker to check every translation. The example translations haven't been checked by one yet.
- Use the app's real button names in each language where they exist.
- The private-data check doesn't catch everything. Look at every screen yourself.
- Only use logos and designs you have the right to use, and don't present a video as official if it isn't.
- Videos are vertical (9:16). The tool was tested on Linux; Windows and Mac may need small changes.

## Contributing

Ideas, bug reports and new example languages are welcome. Please use invented apps and data in examples.

## License

[MIT](LICENSE). You can use, change and share this project, also in commercial work.
