# Debug tools

A private, muted PCSX2 copy lives in `work/emulator/pcsx2` (not committed). It uses its own ports (debug server 21541, PINE 28141;
override with `SCANDAL_DEBUG_PORT`, `SCANDAL_PINE_PORT`). The tools only ever stop that copy, matched by its path. Run from the project folder.

| Tool | Use |
|---|---|
| `tools/debug/emu.py start --iso X [--state F] [--speed N]`, `stop`, `status` | run the emulator hidden and muted; `--speed 6` runs about 5 times faster than normal |
| `emu.py press BTN`, `adv FRAMES`, `shot NAME`, `save/load NAME`, `peek ADDR LEN`, `poke ADDR VAL`, `run "a; b"` | input and capture without window focus |
| `kit.py jump SCENE [ENTRY]` | scene preview: start any script (`007`, `00E` = ending) |
| `kit.py hot` | hot reload of code, font, menus and scripts into the running game |
| `kit.py log [N]` | print the subtitle/log buffer as text |
| `kit.py trace ADDR [HITS]` | registers and caller at a function |
| `kit.py halt ADDR` / `kit.py go` | stop safely at an address / continue |
| `kit.py play FRAMES [SEED]` | autoplay with random choices; reports hangs and Japanese on screen |
| `tour.py FRAMES SEED [SCENES]` | autoplay of every scene, log in `work/source/tour_<seed>.txt` |
| `sweep.py ISO [SCENES]` | show every message and choice of a scene in script order through the game's own renderer; checks the text buffer (`work/source/sweep.txt`) and keeps a picture of each |
| `movie.py FILE PICTURES [SHOT_AT...]` | play any movie in the running game to its end, with screenshots |
| `kit.py state FILE [ADDR LEN]` | read a save state without the emulator |
| `kit.py cover ISO` | scan a built image for Japanese still in use |
| `shots.sh OUT.png COLS names...` | contact sheet of screenshots |
| `tools/eedis.py`, `tools/dis.sh START END` | R5900 disassembly |
| `tools/review.py SCN001` | original and English side by side (local only) |

## Addresses (`tools/debug/addr.py`)
| Name | Value | Meaning |
|---|---|---|
| `P_TEXT` | gp-0x7B34 | text screen object; +0x218 subtitle/log object, +0x324 choice strings |
| `P_SCENE` | gp-0x7AC8 | script manager |
| `SCENE_REQ` | +0x10A4B8 | write scene<<8 \| entry to jump |
| `SCENE_CUR` | +0x10A4BC | current scene |
| `SCENE_CODE`, `SCENE_STR` | +0x10A4C4, +0x10A500 | loaded scripts |
| `OPT_TEXT` | 0x100084 | subtitles on/off |
| `GP` | 0x420FF0 | |

## Useful save states (`work/emulator/states`)
`orig_menu`, `orig_opening`, `orig_d5` (original game); `en_menu`, `en_game`, `en_ready` (waits at a choice, best start for `jump`), `en_presents` (English; `en_ready` is from 0.1.6, the others from 0.1.0, so test movies only from `en_ready`).
A state holds the code of the build that made it: run `kit.py hot` after loading an older one. `hot` refuses states made with another heap start
(`en_choice1`, `en_talk`, `en_opening` are such old ones). Slot 1 holds a private virtual memory card with one test save.

## Reaching rare screens (emulator memory only)
- Staff credits: `poke 22857c 0x24020001`, then `kit.py jump 00E`. Add `poke 228ff0 0` for the 100% message.
- [Ending disclaimer](../work/ui/shots/ending_disclaimer_0.1.8.png): jump to 00E without the credits override, advance past the completion rate, then choose No at the save prompt.
  To see the [100% message](../work/ui/shots/ending_thanks_0.1.8.png) before that prompt, use `poke 100114 0` and `poke 228ff0 0` before jumping. Restart the test copy afterwards.
- Presents: at the main menu `poke 100190 0xffff`, `poke 1000bc 0xffffffff`, `poke 1000c0 0xffffffff`, and 3 to 0x100194+4n; then leave and re-enter the menu.

## Checking subtitle widths
The [Lao Shu comparison](../work/ui/lao_shu_sampling_0.1.7.png) shows the first scene's greeting in WIDE at 4× magnification.
To reproduce it in 0.1.7, boot the ISO and pause at New Game. In the private emulator only, set the SCN001 entry branch
target at `d.u32(d.u32(P_SCENE) + SCENE_CODE + 4) + 0x630` from 0x634 to 0x3984, then start the game.
This skips to the movie with the greeting. Restart after the test.

For a pixel comparison at 640×480, move the text onto the black band by temporarily writing -13 to `d.u32(P_TEXT) + 0x204`.
Wait six frames. Compare the two h crops at (74,28) and (88,28), each 13×23 px. Compare the a at (62,6), 12×17 px,
with (68,6) after setting the same field to -65 and waiting six frames. Matching screen heights remove vertical scaling
as a variable. Restore the original Y value. Both pairs matched exactly on 0.1.7.

## Limits
- `kit.py hot` cannot grow a script past its allocated block, and cannot change how the game was booted (heap, buffer sizes).
- A jump forced while the flash effect of scene 002 ("Those eyes...") runs freezes the game, the original one too. `tour.py` therefore reloads `en_ready` for every scene;
  "stopped" in its log means no new text for a minute: check the screenshot.
- `jump` starts with whatever flags the current game has, so branches that depend on earlier choices may differ.
- Several emulators: hard-link the `pcsx2` folder (real copies of `inis` and `memcards`), then set `SCANDAL_EMU`, `SCANDAL_DEBUG_PORT` and `SCANDAL_PINE_PORT` for every command. `sweep.py` can then split the scenes.
- Random autoplay does not prove that every branch was seen. `sweep.py` shows every line, but without the movies and timing around it.
- The first code word of a scene script points to where it starts (0x610 in every scene); code before that is shared functions.
- The script wait (function 0x24) counts movie pictures: without a running movie it returns at once.
