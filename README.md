# App Tutorial Video

Make clean, vertical how-to videos for any app, in any language, from redrawn phone screens.

![Tutorial frames in English, Arabic and Japanese](docs/preview.jpg)

You describe the screens and the steps once. One command makes a 1080x1920 video with animated taps, highlights, word-by-word subtitles and your voiceover, plus an `.srt` file. Run it again for the next language.

It works as a **skill for Claude**, which can prepare the screens, script and translations with you, or as a **plain Python tool** without any AI.

## Why redraw the screens?

- **Translation:** every word on the screen can change, not only the subtitles.
- **Privacy:** no real names, emails or card numbers from a screen recording.
- **Easy updates:** when a button is renamed, change one line of text and make the video again.

## What it does

- Uses your brand: name, colors, logo, font, intro and outro
- Supports right-to-left languages, and languages written without spaces, such as Japanese
- Keeps highlights and taps on the right button when a translation changes the layout
- Splits one voice recording into lines by finding the pauses
- Shows typing, scrolling, taps and screen transitions
- Warns about missing translations, cut-off text and possible private data

## Quick start

You need Python 3, [ffmpeg](https://ffmpeg.org), and a font for each language, such as [Inter](https://rsms.me/inter/) or [Noto Sans](https://fonts.google.com/noto).

```bash
pip install -r requirements.txt
playwright install chromium

python3 scripts/tutor.py check  example       # look for problems
python3 scripts/tutor.py stills example en    # one picture per scene
python3 scripts/tutor.py video  example en    # example/out/add-habit-en.mp4
```

The example is a small invented app in English (`en`), Spanish (`es`), Arabic (`ar`) and Japanese (`ja`). It has no voiceover, so it plays with sound effects only.

## Make your own

1. Copy the `example` folder.
2. In `tutorial.json`, set your brand and list your scenes.
3. In `screens/`, draw each screen as a small HTML file, with texts written as `{{key}}`.
4. In `strings/`, make one file per language with all its texts.
5. Optional: add your recording as `voice/en.mp3`, with a short pause after every line.
6. Run `check`, look at the `stills`, then make the `video`.

A scene looks like this:

```json
{"screen": "home", "line": "open", "step": "add", "highlight": "#plus", "tap": "#plus"}
```

All options are described in [SKILL.md](SKILL.md).

## Use it with Claude

Add this folder as a skill (in Claude Code: `~/.claude/skills/app-tutorial-video`), then ask, for example:

> Make a tutorial that shows how to reset a password in our app. English and Spanish. Here are the screenshots.

## Good to know

- Ask a native speaker to check every translation. Software can't judge wording or pronunciation.
- Use the app's real button names in each language where they exist.
- The private-data check catches common mistakes, not all of them. Look at every screen yourself.
- Only use logos and designs you have the right to use, and don't present a video as official if it isn't.
- Videos are vertical (9:16) only. The code was tested on Linux; other systems may need small changes.

## Contributing

Ideas, bug reports and new example languages are welcome. Please use invented apps and data in examples.
