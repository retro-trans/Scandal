# Scandal — translation project

An English fan translation of *Scandal* for PlayStation 2. The patch supports the Japanese DVD edition **SCPS-15001**. Dialogue, choices and menus are in English. The original Japanese voices remain.

## Contribute

We welcome proofreading, route testing and reports from real PS2 hardware. Join the [Retro translation Discord](https://discord.gg/nZBZfTDfCP) or [open an issue](https://github.com/retro-trans/Scandal/issues). Include the scene, your last choice, the patch version and a screenshot if possible. Mark spoilers and tell us which Window setting you used for display problems.

## Play it

[Download Scandal English v0.8.0](https://github.com/retro-trans/Scandal/releases/tag/v0.8.0), the first public patch. It covers the story, endings, message log, options, controls, extras and credits.

### Recommended display settings

We recommend playing *Scandal* with your TV or PCSX2 set to a **16:9 aspect ratio**. In the game, set **Option → Text** to **ON**. The patch adds two modes under **Option → Window**.

- **FULL** fills the 16:9 screen with subtitles and choices over the picture. It crops a little from each side. Menus and the message log appear wider.
- **WIDE SUB** keeps the WIDE picture size and shifts it up so the speaker’s name and two lines of dialogue fit in the lower black bar. Select it one step to the right of WIDE.

The original **WIDE** mode remains the default and shows subtitles over the picture.

![Lao Shu speaking to Saki with subtitles in the lower black bar](work/ui/shots/wide_sub_0.1.9.png)

### Apply

Use an unmodified ISO from your own disc. Keep the original and back up your memory card.

1. Open [Retro Trans](https://github.com/retro-trans/retro-trans-tools/releases/latest) and choose **Automatic**. Refresh the catalog, select your ISO and check that it identifies *Scandal*.
2. Choose the latest English version and patch to a new file. Automatic checks the finished image.
3. Boot the new ISO from a fresh start. Loading an emulator save state can restore old code. Before using a card with an older build, switch WIDE SUB back to WIDE.

| Platform | Edition | Required input | Full patch |
| --- | --- | --- | --- |
| PS2 | Japan · SCPS-15001 | Original DVD ISO, 4,310,269,952 bytes | [`Scandal-en-0.8.0.xdelta`](https://github.com/retro-trans/Scandal/releases/download/v0.8.0/Scandal-en-0.8.0.xdelta) |

For manual installation, put the patch next to the ISO and run xdelta3.

```sh
xdelta3 -d -s "Scandal (Japan).iso" Scandal-en-0.8.0.xdelta Scandal-en-0.8.0.iso
```

| ISO | SHA-256 |
| --- | --- |
| Original | `fd7f88ce39d64afb8b947a6636eb2a36afdc11fb0c058d8653bc1387f45cd695` |
| English v0.8.0 | `a9bfef25348de86f7efde4abb2c6bd2fc3e4013adbf9d36425f03061c989cdef` |

Compare the patch with [SHA256SUMS.txt](https://github.com/retro-trans/Scandal/releases/download/v0.8.0/SHA256SUMS.txt). The [build manifest](https://github.com/retro-trans/Scandal/releases/download/v0.8.0/BUILD-MANIFEST.json) lists the source revision and all three file hashes. The output should be 4,314,136,576 bytes.

## Check the translation

After [extracting the text](docs/build.md), run `py -3.11 -X utf8 tools/review.py SCN001`. Each row pairs a dialogue ID or choice with the original from your disc and its English translation. Keep the bilingual listing local. For a correction, report the ID and suggested English wording.

## Translate it

Follow the [build and editing guide](docs/build.md) to extract the scripts, edit the English JSON, regenerate graphics and build a test ISO. Preserve IDs, timed segments and the order of choices. Check meaning against the original, edit for clarity and character voice, then proofread in context.

## What is here

| Path | Purpose |
| --- | --- |
| [work/translation/en](work/translation/en) | English scripts, UI strings, scene titles and captions |
| [work/glossary](work/glossary) | Names, terminology and character notes |
| [work/ui](work/ui) | UI coordinates and display checks |
| [tools](tools) | Extraction, layout, graphics, disc building and review |
| [Format and hardware notes](docs/analysis.md) | Disc layout, text renderer and changes to check on a console |
| [Debug tools](docs/debug_tools.md) | PCSX2 scene inspection and test procedures |
| [Background text](docs/background_text.md) | Longer translations of brief on-screen articles, with spoilers |

## Using these tools

Use 64-bit Python 3.11 on Windows. The [build guide](docs/build.md) lists the libraries, compiler, fonts and FFmpeg requirements. After extraction, check line widths with `py -3.11 -X utf8 tools/build.py 0.8.0 --check`. Run `py -3.11 -X utf8 tools/strip_jp.py` before committing. Keep original scripts, extracted files, disc images and saves out of Git.

## Do not sell this

This fan patch is free for noncommercial use. Do not sell it, charge for access or bundle it with a game or device for sale. Supply your own copy of the game. Please share the release link.

## Credits

- **pow** leads the project.
- Production I.G and Sugar & Rockets created the original game.
- AI assisted the translation, editing and tool development. The story text went through accuracy review, editing for clarity and voice, and proofreading.
- [Open Sans SemiBold](tools/fonts/OFL.txt) is distributed under the SIL Open Font License. The project uses FFmpeg for video work, xdelta3 for patching and PCSX2 for testing.

## Status

All 13 story scripts, the ending, choices and menus have English text. There are 66 captions across 49 movies, plus two captioned stills. The logo, save icon title and some small background text remain in Japanese.

A clean rebuild, manual xdelta3 and Retro Trans Automatic 0.5.29 produced identical English ISOs. PCSX2 testing covered dialogue, choices, display modes, saves and ending screens. Full route coverage and physical PS2 testing are pending. If a TV cuts off the last line in WIDE SUB, try WIDE. See the [changelog](CHANGELOG.md) for display fixes and known limitations.
