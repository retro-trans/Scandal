# Changelog

## Documentation - 2026-12-24
- Added the recommended 16:9 aspect ratio and explained FULL and WIDE SUB in the README and v0.8.0 release notes.

## 0.8.0 - 2026-12-23
First public English patch for the Japanese PS2 release (SCPS-15001).

- Ships the tested 0.1.9 game image changes, including consistent subtitle lettering, the full ending disclaimer and the new WIDE SUB option.
- Adds Retro Trans Automatic support, a full xdelta patch, SHA-256 checksums and build documentation.
- The English image is identical to the local 0.1.9 build. The patch header now names the output Scandal-en-0.8.0.iso.
- Physical PS2 testing and a complete playthrough of every route are still pending.

## 0.1.9 - 2026-12-23
### Added
- **Option > Window > WIDE SUB** puts the speaker and both subtitle lines in the lower black bar. The picture moves up 24 pixels and keeps its WIDE dimensions. Auto and Log indicators move to the upper bar.
- WIDE remains the default. With D.Effect off, FREE is still available between WIDE SUB and FULL.

### Known limits
- Tested in PCSX2 only. Check the bottom margin on TVs with overscan. Older emulator save states restore the previous menu code.

## 0.1.8 - 2026-12-23
### Fixed
- The ending disclaimer now shows all of “places” and the end of “coincidental.” The wider text area stays centred.
- The 100% completion message now shows the full thank-you line beside the portrait. All seven rows use the same horizontal scale.

### Tools
- The build checks the pixel width of every line on both screens, including room for the outline.

### Known limits
- Tested in PCSX2 only. Boot the new ISO to pick up the layout changes. Older emulator save states restore the previous widths.

## 0.1.7 - 2026-12-23
### Fixed
- Repeated letters in subtitles and the message log could look narrower or lose part of a stroke near a 24-pixel boundary. Each block now samples its full width. The font, spacing and line breaks are unchanged.

### Known limits
- Tested in PCSX2 only. Boot the new image and load a memory-card save. Older emulator save states restore the previous drawing code.

## 0.1.6 - 2026-12-23
### Changed
- All game text now uses Open Sans SemiBold at its natural width, with the font's own letter spacing. Wide letters such as W and m are no longer squeezed.
- New text shadow: a smooth, even outline with a soft shadow, the same for subtitles, choices, log, menus and credits. Letter edges are smooth.
- 41 long lines trimmed so that none needs more rows than before.
### Fixed
- Names, titles and help lines are drawn at their exact width, so the wider letters are not cut off at the end.
### Known limits
- Tested in PCSX2 only.

## 0.1.5 - 2026-12-23
### Added
- Option > Window > FULL: the picture fills a 16:9 screen, with subtitles and choices over it. Set the TV or PCSX2 to 16:9. The setting is saved.
### Changed
- Subtitles and choices are back in their original positions. STANDARD shows them below the picture, WIDE over it.
- Help lines in the Option menu are no longer squeezed; the two longest are shorter.
### Known limits
- Tested in PCSX2 only. FULL draws more pixels than WIDE and has not been tried on a real PS2.
- In FULL, menus, the log and the pause menu look wider than normal on a 16:9 screen.

## 0.1.4 - 2026-12-23
### Changed
- New letter shapes for subtitles, choices, log and menus: wider and slightly lower, with even spacing. The old ones looked squeezed.
- Subtitles sit near the bottom of the picture. Lines with one row of text were a row too high.
- The highlighted choice grows evenly instead of only getting taller, and all choices sit slightly higher.
- 23 long lines shortened by a few words, plus one matching line, so no line needs more rows than before.

### Known limits
- Tested in PCSX2 only. Voices are unchanged (all are subtitled).
- Not captioned: number plates and small blurred signs in street backgrounds.

## 0.1.3 - 2026-12-23
### Fixed (found by playing scenes 1 and 2)
- The plate beside the antique shop's door now has a caption (66 captions in 49 movies).
- The magazine headline caption about Jill Souther now matches the headline Saki calls out when taking the photo.
- Leaving the save screen asked "Finish saving?"; it now asks "Exit the save screen?".

### Known limits
- Tested in PCSX2 only. Voices are unchanged (all are subtitled).
- Not captioned: number plates and small blurred signs in street backgrounds.

## 0.1.2 - 2026-12-22
### Translation
- Eight more captions (65 in 49 movies): key points of the newspaper report on the murder, more of the magazine article on Jill Souther, the rest of
  the fitting-room notice, and the printed message on the credit slip.
- Full translation of the newspaper report and a summary of the readable magazine text in `docs/background_text.md`.

### Known limits
- Tested in PCSX2 only. Voices are unchanged (all are subtitled).
- Not captioned: number plates and small blurred signs in street backgrounds.

## 0.1.1 - 2026-12-22
### Translation
- English captions for the remaining readable signs: 49 movies now carry captions (14 before). New ones include the Chinatown gate, the antique shop, magazine
  covers, the publisher's window, Nodoka's door plate, the police station notice board, shop and bar signs.
- Two still pictures have captions too: the police station and the Chinatown gate at night.

### Fixed
- The music note in three lines was drawn as a vertical bar.

### Tools
- `tools/still_text.py`: captions for still pictures (reads and writes the console's IPU picture format).
- `tools/debug/sweep.py`: shows every message and choice of a scene in the game without playing the routes, compares the text and photographs it.
- `tools/movie_text.py` accepts movies whose original already holds damaged pictures, as long as the result shows exactly the same decoder warnings.

### Known limits
- Tested in PCSX2 only. Voices are unchanged (all are subtitled).
- Not captioned: number plates, small blurred signs in street backgrounds, the body text of articles and of the credit slip.

## 0.1.0 - 2026-12-22
First English build.

### Translation
- All 13 story scripts and the ending script, choices, message log, menus, options, memory card messages, scene titles, Presents, music player and staff credits.
- Controls screen redrawn in English.
- Story lettering inside the animation (14 movies: "Six Months Later", the threat in blood, headlines, the address note, graves, signs) has English captions.
- Three passes on the story text: accuracy, editing for clarity and voice, proofreading. Glossary in `work/glossary/`.

### Program
- Proportional font (VWF) for subtitles, message log, choices, menus and credits; line breaks measured in pixels.
- Subtitles are on by default (Option > Text); the original default is off.
- Longer text and larger scripts supported; the disc's second file index (`VFILE.INF`) is updated with the ISO directory.

### Fixed during development
- Hang at boot with a memory card inserted (text written over a live variable). The build now checks for this.
- Wrong character in "Episode" on the ending screen; ending text centred.

### Tools
- Movie captions (`tools/movie_text.py`) and in-game movie player (`tools/debug/movie.py`).
- Extraction, build, layout check, font, emulator control, scene jump, hot reload, tracer, autoplay, coverage scan. See `docs/debug_tools.md`.

### Known limits
- Tested in PCSX2 only. See "Real hardware" in `docs/analysis.md`.
- Voices are unchanged. Background lettering without story meaning (shop signs, the police station sign, small print of articles) stays Japanese.
- The logo and save data icon title keep their original style (the console browser needs full-width letters).
