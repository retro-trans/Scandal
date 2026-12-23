# Build and edit Scandal

Use PowerShell in the repository root on Windows with 64-bit Python 3.11, MinGW-w64 GCC and FFmpeg on PATH. The graphics tools use Segoe UI Bold, Arial Bold and Arial Narrow Bold from Windows. Use an FFmpeg build with the IPU demuxer and MPEG-2 encoder. The bundled Open Sans font is used for game text.

## Extract

Place the Japanese SCPS-15001 DVD image at `work/source/iso_src/Scandal (Japan).iso`. Check the [source hash](../README.md#apply) first.

```powershell
py -3.11 -m pip install numpy Pillow opencv-python capstone
gcc -shared -O2 -o tools/native/cpg.dll tools/native/cpg.c
py -3.11 -X utf8 tools/dump_small.py "work/source/iso_src/Scandal (Japan).iso" work/source/files 4194304
New-Item -ItemType Directory -Force work/source/elf
Copy-Item work/source/files/SCPS_150.01 work/source/elf/
py -3.11 -X utf8 tools/extract_ssc.py
py -3.11 -X utf8 tools/elf_strings.py
py -3.11 -X utf8 tools/review.py SCN001
```

## Edit and review

Use [the English files](../work/translation/en). A script entry maps a stable ID to an array of strings. Edit the strings in place. Preserve the array length, timing markers and choice order. Use the glossary for names. Review accuracy first, then edit for clarity and voice, then proofread the result on screen.

A local file like `SCN001.txt` takes precedence over `SCN001.en.json` if present. In that workflow, edit the pipe-separated text and run `py -3.11 -X utf8 tools/strip_jp.py` to export English JSON. That command replaces matching JSON files. Keep the extracted Japanese, bilingual listings and text work files local.

## Build

Generate all graphics once. Repeat the relevant graphics step when changing captions, controls or display labels. For dialogue-only edits, rerun just the layout check and build.

```powershell
py -3.11 -X utf8 tools/pad_image.py
py -3.11 -X utf8 tools/option_image.py
py -3.11 -X utf8 tools/still_text.py
py -3.11 -X utf8 tools/movie_text.py
py -3.11 -X utf8 tools/build.py 0.8.0 --check
py -3.11 -X utf8 tools/build.py 0.8.0
Get-FileHash work/output/Scandal-en-0.8.0.iso -Algorithm SHA256
```

Use a fresh version number for modified builds. The builder updates an existing output of the same name. Review any missing IDs, segment mismatches or excessive widths before testing. In v0.8.0 the layout check reports 59 longer messages that scroll. Compare an unchanged rebuild with the [release hash](../README.md#apply). Font and FFmpeg versions may affect generated graphics. Boot the built ISO and check the edited scenes in context. See [debug tools](debug_tools.md) for optional local PCSX2 checks. Emulator files and test saves are private to each setup.
