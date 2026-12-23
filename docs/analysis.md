# Technical notes

## Disc
ISO9660 + UDF, 2104624 sectors. Executable `SCPS_150.01`, scripts `SSC/*.SSC`, video/photos in `S0xx`, menus in `SYSTEM`.
`VFILE.INF` is a second file index (name[14], u16, dir[8], u32 LBA, u32 sectors). The I/O processor module loads files through it,
**not** through the ISO directory, so both must be updated when a file moves. `tools/build.py` does this.

## Scripts (`tools/ssc.py`)
Header: u32 code offset, ?, code size, string offset, string size. Code is a stream of 32-bit words; strings are addressed by push operands.
All 15 scripts are loaded at boot. Text control codes are two bytes: 02 colour, 04 wait, 05 end, 06 new line, 07 clear.
One message can be several timed segments; the translation keeps the same number of segments so lines stay in step with the voices.

## Text engine and VWF (`tools/vwf.py`, `tools/font.py`)
- The original draws every character in a 24 px cell. Hooks replace the subtitle, log, menu and choice drawing loops with a pen-position renderer.
  ASCII bytes use Open Sans SemiBold (22 px, real advance widths rounded to whole pixels, half of the rounding error on each side of the letter).
  Full-width Latin letters, digits and `!` (CONTINUE, Yes/No, THE END...) use the same glyphs centred in 24 px. Other Shift-JIS characters are not drawn any more; the build has none.
- Glyphs are 26 rows high, baseline at row 19, stored as strips of 16 px; letters wider than that have two strips (`STRIPNO` gives the first one).
- **Outline and shadow are part of the glyph.** Pixel values 1-5 are shadow of rising strength, 6-15 letter coverage on top of full shadow. `SYSTEM/FONT/FONTPAL.DAT`
  (written by the build) gives each value its opacity: seven letter palettes and one black shadow palette. The game draws a string once with the shadow palette and once with the
  colour palette, both at the same place; the original offsets are zero now. Subtitles needed six draws per cell before, now two. Overlapping glyphs keep the larger value of each pixel.
- Subtitles and log share one buffer of 6-byte cells {u16 code, u16 flags, s8 colour, s8 style}. The game never wraps it and only resets it at choices.
- Line breaks are measured in pixels by the build (548 px: the 23 colour cells of a row less 4 px for the outline); 3 rows are visible (name + 2), longer lines scroll as in the original.
- Choices: `chsel` replaces two calls to 0x205F10 (one per drawing path). The highlighted choice was 38/26 taller but not wider; it is now about
  1.2 times larger both ways, around the same centre.
- Menu help lines keep their full width up to 24 letters (the game squeezed anything over 18).
- Colour is stored per 24 px cell, so the build keeps coloured text aligned to cells (red "Choice:" label).
- The subtitle and log renderer draws each 24 px cell as a separate quad. Originally its U coordinates ran from 0.5 to 23.5 across
  23.9375 screen pixels. The slight stretch restarted at every cell and thinned strokes at the edges. Since 0.1.7 the two right
  vertices (0x211EE4 and 0x2120E0) end at 24.4375, matching the screen span. At 1:1 each column samples the centre of its texel.
  FULL still scales the corrected row to 75% width.
- The game sized many strings as 12 px per character; `credlen` returns the real width instead (nine calls). 0x226088 (Replay) keeps the original: it scales a fixed 480 px source.
- The capital and small sigma cells of the font hold a variant kanji (U+20BB7), used in one staff name.
- Some strings are bumped by one byte at run time (a compiler workaround for 0x5C); those instructions are neutralised (`BUMPS`).
- Save titles (`icon.sys`) stay full-width Shift-JIS because the console browser requires it.
- Subtitles are ON by default (Option > Text). The original default is off, which would hide the translation.

- Two other run-time writes put 0x5C into the episode names; they are removed too (0x224FAC, 0x224FCC, 0x228C90).
- The added segment has a fixed size of 48 KB (`RESERVE`), so the heap start does not move between builds.
- **String slots:** the padding of a string ends at the next 8-byte boundary. Zero bytes after that can be live variables: an early build
  wrote text over one at 0x419728 and the game hung at boot with a memory card inserted. The build now stops if it changes any data byte
  outside a known string, pointer or the heap pointer.

## Window modes
Setting at 0x100078: 0 STANDARD, 1 WIDE, 2 FREE (own position, only offered with D.Effect off), 3 FULL, 4 WIDE SUB.
Layout table at 0x100000: picture, subtitles, choices, 16 bytes each (int x, int y, float scale x, float scale y); 0x100030 holds the FREE positions.
The Option screen fills the table when it closes (0x2211D8). The game stores setting and table in its system save, so FULL comes back after a restart.
- FULL is a 16:9 picture for a TV or emulator set to 16:9: the 640x320 frame (picture area 592x296) is drawn 726x484 at -43,-18, which crops about 2.5 %
  left and right. Text is 3/4 wide so it looks normal on a 16:9 screen; menus, log and pause menu are not adjusted and look wider there.
- WIDE SUB (0.1.9) keeps the WIDE scales and choice positions. The movie starts at y=40, putting the bottom of the visible 296 px picture at y=348.
  The text origin is y=342. The renderer adds 13 px before drawing three 26 px rows at y=355, 381 and 407. The Auto and Log badges start at y=16.
- `window_table` maps the saved IDs to label positions and left/right actions. WIDE SUB follows WIDE in both layouts.
  `tools/option_image.py` writes SYSTEM/O_MOJI.PCG. The two unused cells beside STEREO/MONO hold single-line and stacked WIDE SUB labels.
  The stacked version leaves room for FREE with D.Effect off. The .CPG copy is unused.
- Code: `winstep` (cursor movement), `helpwin` (help line), `winfull` and `winbelow` (layout), `winstatus` (Auto and Log badges),
  `chfull` (script command 0x21C5C8, which moves the choices for screen effects).

## Movies (`tools/movie_text.py`)
- PSS: MPEG-2 program stream, video 640x320 progressive at 30 fps (4096-byte packets), sound in private stream 0xBD. Groups of 30 pictures (some 15),
  I BB P BB P..., open groups except the first. Each video packet carries the time stamps of the first picture that starts in it; tick = 3000.
- Captions are listed in `work/translation/en/movies.json` (picture range, text, fades). Only the groups with a caption are re-encoded, from the decoded
  original. New groups are never larger than the old ones, the gap is zero stuffing, so file size, sound, packets and data rate stay the same.
- The tool stops if picture types, order, coding flags, time stamps or anything outside the video packets would differ, or if a decoder complains about anything it does not already
  report for the original (13C15_21 and 2AC04_17 hold damaged pictures on the original disc, outside the captions).
  (ffmpeg's `-alternate_scan` option silently turns on interlaced syntax; it must not be used here.)
- Still pictures (`PIC/*.PCG`, type 2) are single IPU frames; ffmpeg reads them with an `ipum` header in front. Two show signs and get a caption from
  `tools/still_text.py` (`work/translation/en/stills.json`): it parses the picture down to its coefficients (flags 0x10: alternate scan, table B-14, no DCT type),
  replaces only the 16x16 blocks under the caption and writes the rest back unchanged. Header word 1 is the file size.

## Endings and unlocks (all in memory at 0x1000xx, saved to the card)
0x1000BC/0x1000C0 bit masks of endings seen; 0x100114 = 100% message shown; 0x100190 unlocks Presents; 0x100194+4n unlocks item n.
Staff credits play only after four of the endings (codes 0x1E-0x21).

The ending disclaimer and 100% completion message have fixed source rectangles independent of the dialogue wrapper.
The disclaimer uses one width for both the source and the centred destination (0x229D78). Build 0.1.8 changes it from
408 to 440 px for a longest line of 434 px. Both paths for the completion message (0x229594 and 0x229BCC) use a
456 px source for the longest line of 449 px, drawn at x=292 with a width of 320 px beside the portrait.
`build_elf` checks all ten strings against these limits with four pixels of padding.

## Real hardware: what could break
Tested in PCSX2 only. Nothing below is known to fail on a console, but each point needs a console test.

| Change | Risk |
|---|---|
| Second ELF segment at 0x650E80 (code, font, relocated strings) | Needs a loader that honours two PT_LOAD entries; the BIOS and OPL do |
| Heap starts later: crt0 (0x20006C, 0x200074) and the C library break pointer (0x40E4F4); larger text buffers; larger resident scripts | Measured in save states: up to 0.1.5 heap top 0x1850000 instead of 0x182A000 (152 KB more), about 7.7 MB still free; 16 KB more since 0.1.6. Low risk |
| Changed files are appended at the end of the disc, with ISO directory and `VFILE.INF` updated | Longer seeks. The UDF tables still describe the original files (the game does not read them) |
| 49 movies have re-encoded picture groups with zero stuffing between pictures | Legal MPEG-2 and same data rate; a picture may arrive up to 20 KB (about one frame) later than before, inside the 229 KB decoder buffer. Played to the end in PCSX2 at normal speed |
| Two still pictures are 5 KB larger (24,948 and 41,427 bytes) | Other stills are up to 63,698 bytes, so the size is within what the game already loads |
| Uncached/cached writes | The renderer writes the same line buffers as the original code, at the same point of the frame. Since 0.1.6 it compares pixels where letters overlap, so a full log page takes longer to prepare, while drawing takes fewer passes; not measured on a console |
| Text palettes with transparency (`FONTPAL.DAT`) | Normal alpha blending that the game already had switched on for text; low risk |
| Horizontal sampling of subtitle and log cells (0.1.7) | Two immediate values in the existing GS packet builder. Same geometry, draw count and buffers. At the last cell the endpoint lies inside the 640 px row. Check stroke consistency on a console, especially with FULL scaling |
| Ending text rectangles (0.1.8) | Nine layout constants changed. Both source rectangles fit the existing 640 px rows. No extra buffers or draws. Check the right margin of the completion message on a TV with overscan |
| Highlighted choice size (0x210CF4, 0x211160) | A few extra floating point instructions per frame; low risk |
| Window = FULL | About 1.7 times as many pixels to draw for the picture than WIDE, with parts outside the screen (cut off by the GS). Only when chosen; WIDE stays the default. If a real PS2 drops frames, use WIDE or STANDARD |
| Window = WIDE SUB | Same picture and text sizes as WIDE. One more label in the existing menu texture. The final text row ends 15 px above the bottom of the 448 px frame. Test TV overscan and switch back to WIDE before using the card with earlier builds that do not recognise ID 4 |
| Short loops | The EE short-loop bug is avoided: loops shorter than 7 instructions are padded or contain a call |
