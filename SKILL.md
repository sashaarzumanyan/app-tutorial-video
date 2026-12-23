---
name: app-tutorial-video
description: "Make a vertical how-to video for any app or website from redrawn phone screens, with voiceover, word-by-word subtitles, taps and highlights, in one or many languages, including right-to-left."
---

# App tutorial videos in any language

Turns a recording, screenshots or a description of an app flow into a clean 1080x1920 tutorial. Screens are redrawn as HTML, so every text can be translated and no private data from the recording is shown. One command makes each language.

Use it for: how-to videos, onboarding, help-centre and social clips, and translating such a video. Not for editing camera footage or cutting an existing video.

## Order of work

1. **Understand the flow.** Go through the recording or screenshots. List each screen, what is tapped and the exact wording. Never invent a step, button or result. Ask about anything unclear, and flag errors seen in the recording instead of hiding them.
2. **Agree on the basics** (ask only what is missing): languages, brand name and colour, logo, who the video is for, voice or no voice.
3. **Script.** One short sentence per action, about 10-14 words. Get the source language approved before translating.
4. **Translate** interface, steps, subtitles and titles. See "Wording".
5. **Build** screens and texts, run `check`, look at `stills`, fix, then make the `video`.
6. **Voice.** The user records or generates it from the script (any text-to-speech tool or a person), then make the video again. Without a voice file the video has estimated timing and sound effects only: call it a draft.
7. **Deliver** the MP4 and SRT for each language, and say what is unconfirmed.

## Commands

Copy `example/` to a new work folder first; it is a complete small project in English, Spanish, Arabic and Japanese for an invented app.

```bash
python3 scripts/tutor.py check  PROJECT          # missing translations, cut-off text, possible private data
python3 scripts/tutor.py stills PROJECT es       # one picture per scene: always look at it
python3 scripts/tutor.py video  PROJECT es       # out/<name>-es.mp4 and .srt
```

Needs Python with `playwright` (Chromium installed), `opencv-python`, `numpy`, and `ffmpeg`. Fonts must cover every language: Noto Sans has a version for nearly all scripts.

## Project folder

| Path | What goes there |
|---|---|
| `tutorial.json` | Name, brand, list of scenes |
| `screens/*.html`, `screens/style.css` | One HTML snippet per screen, drawn at 440x978 px, texts as `{{key}}` |
| `strings/<lang>.json` | All texts of one language |
| `voice/<lang>.mp3` or `.wav` | Optional: one recording of all lines, in order, with a pause after each |
| `voice/<lang>/01.mp3 ...` | Or one file per line |

**Brand** (`tutorial.json`): `name`, `accent` (highlights, spoken word), `on_accent`, `background`, `text`, `font`, optional `logo` (PNG or SVG), `intro_video` / `outro_video` (one path, or one per language: `{"en": "intro-en.mp4"}`). Without videos, title cards are made from the name and `titles`; `intro_seconds` and `outro_seconds` change their length. Best in 1080x1920: other shapes get black bars.

**Scene:** `screen`, `line` (key in `lines`), `step` (key in `steps`), and if needed:
- `highlight`: a CSS selector, or `[{"at": 0.4, "on": "#email"}, ...]` to move with the voice (0 = start of the line, 1 = end)
- `tap`: selector of the button tapped at the end
- `type`: `[{"into": "#name", "text": "ui.key or plain text"}]`
- `scroll`: selector of a long text with `overflow:hidden`; add `data-scroll` to it
- `enter`: `push` (default), `fade` or `none`; `min`: shortest length in seconds

Highlights and taps follow the element, so they stay in place when a translation changes the layout.

**Texts** (`strings/<lang>.json`): `ui`, `steps`, `lines` (`|` starts a new subtitle), `titles` (`intro`, `outro`); optional `dir: "rtl"`, `font`, and `keep` (keys that should stay the same as the source, such as brand names). Set `source` in `tutorial.json` if the source language is not `en`.

## Screens

- Match the real app: same order, text sizes, weights and colours. No filmed background, no zooms.
- Use `inset-inline`, `margin-inline` and flex instead of left/right, so right-to-left languages mirror correctly.
- Let buttons and labels grow or wrap. German, Russian or Finnish can be much longer than English. Shorten the wording before shrinking the text.
- Redraw simple icons. For logos and card art, use files the user supplies and has the right to use.

## Wording

- Find the app's real text in each language (its own language setting, website, help pages, or screenshots from the user). Exact button names matter most.
- Where no official text exists, translate naturally and mark it as **our translation, not confirmed**. Never present it as official.
- If the app itself has no version in that language, say so: viewers will see different screens on their phone.
- Legal texts, prices, limits and medical or financial statements need approval from the owner in every language.
- Ask for a native speaker to review each language. Software cannot judge pronunciation.
- Say "you" in the way that fits the audience (formal or informal) and keep it the same throughout.

## Privacy and trust

- Recordings often show names, emails, phones, card numbers, codes and balances. Never copy them. Use `0000 0000 0000 0000`, `00/00`, `000`, `name@example.com`, `Name Surname`. `check` catches some of this, not all.
- Only make tutorials that the user may make. A video must not pretend to come from a company the user does not represent, or lead viewers to give codes, passwords or card data to someone. If it covers another company's app, use the app's name in plain text and say it is an independent guide.
- Tell viewers to keep codes and card details private when the flow shows them.

## Voice

Give the user a plain text file per language with the lines in order. Suggest a pause of 1-1.5 s after every line; in tools that support it, `<break time="1.5s" />`. Spell brand names the way they should sound.

The tool finds the pauses itself, without knowing the language. If a line shows `CHECK this cut by ear`, or its speed is far from the others, listen to it. Fix it with longer pauses, or use one file per line.

## Check before sending

- `check` reports nothing left to fix, and you have looked at the stills of **every** language: nothing cut off, no text from another language, highlights on the right element.
- Step order and wording match the source material.
- Speech, subtitles and taps line up. Watch at least the first and the last scene of the finished video.
- Say plainly what is a draft, what is our translation, and what still needs approval.
