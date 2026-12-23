"""UI map: writes ui_elements.json and labelled screenshots from ELEMENTS. Run from the project folder.
Boxes are x, y, w, h in the 640x480 screen, measured on screenshots of build 0.1.0 (about 4 px accuracy).
src: 'texture' = English art already in the original, 'text' = string drawn with the game font (VWF)."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
HERE = Path(__file__).parent; K = 640 / 475          # boxes below were read on 475x356 thumbnails
ELEMENTS = {
 'menu': [('new_game', 0, 48, 186, 26, 'texture', 'New Game', ''), ('data_load', 0, 83, 186, 26, 'texture', 'Data Load', ''), ('option', 0, 118, 186, 26, 'texture', 'Option', ''),
          ('replay', 0, 152, 186, 26, 'texture', 'Replay', ''), ('exit', 0, 187, 186, 26, 'texture', 'Exit', ''), ('help_line', 285, 289, 150, 22, 'text', 'Load Data', 'help for the selected item, up to 2 rows')],
 'option': [('window', 20, 48, 170, 26, 'texture', 'Window', ''), ('text', 20, 118, 170, 26, 'texture', 'Text', 'subtitles; ON by default in the English build'), ('values', 195, 48, 110, 165, 'texture', 'ON / OFF', ''),
            ('title', 52, 294, 82, 28, 'texture', 'Option', ''), ('help_line', 285, 289, 150, 22, 'text', 'Window Position', '')],
 'load': [('title', 20, 16, 64, 28, 'texture', 'Load', 'Save / Replay use the same layout'), ('keys', 16, 162, 80, 64, 'text', 'button: OK', 'small text'), ('slot', 132, 90, 76, 80, 'texture', '01', 'slots 01-50'),
          ('thumbnail', 222, 44, 234, 126, 'texture', '', ''), ('place', 223, 185, 228, 36, 'text', "Ren's Apartment", 'scene title; also in the save file'), ('message', 18, 262, 440, 82, 'text', 'Load this file?', '3 rows; Yes / No on the row after the text')],
 'presents': [('grid', 48, 30, 378, 250, 'texture', '', '8 x 5 icons'), ('keys', 188, 240, 195, 36, 'text', 'button: OK', 'small text'), ('title', 54, 294, 104, 28, 'texture', 'Presents', ''), ('item_name', 232, 291, 200, 22, 'text', 'Ending List', '')],
 'endings': [('episode_list', 16, 18, 182, 284, 'text', 'Episode 01', '35 entries; ????????? until seen'), ('stats', 238, 38, 200, 126, 'text', 'Endings cleared', '4 rows'), ('preview', 226, 178, 238, 126, 'texture', '', ''), ('title', 44, 294, 130, 28, 'texture', 'Ending List', '')],
 'music': [('heading', 84, 62, 100, 24, 'text', 'Ending Theme', ''), ('song', 130, 97, 214, 20, 'text', 'Lovers', ''), ('credits', 120, 124, 290, 138, 'text', 'Hysteric Blue', ''), ('keys', 142, 266, 165, 36, 'text', 'Play / Stop / Cancel', 'small text')],
 'dialogue': [('name', 32, 224, 400, 20, 'text', 'Ren', 'row 1 of the message'), ('message', 32, 245, 402, 42, 'text', '', '536 px per line; longer messages scroll'), ('auto', 416, 304, 52, 18, 'texture', 'Auto', '')],
 'choice': [('selected', 28, 202, 420, 42, 'text', 'Yes, please', 'centred'), ('other', 40, 242, 398, 24, 'text', "I'll do it myself", 'centred, dimmed')],
 'pause': [('continue', 164, 126, 146, 20, 'text', 'CONTINUE', ''), ('option', 164, 147, 146, 20, 'text', 'OPTION', ''), ('save', 164, 168, 146, 20, 'text', 'SAVE', ''), ('game_end', 164, 189, 146, 20, 'text', 'GAME END', '')],
 'log': [('choice_label', 32, 227, 60, 22, 'text', 'Choice:', 'red; 3 cells of 24 px'), ('choice_text', 94, 227, 330, 22, 'text', 'Yes, please', ''), ('entry', 32, 290, 410, 42, 'text', '', 'name row + message rows; up/down scrolls')],
}
out = []; f = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 13)
for scr, els in ELEMENTS.items():
    im = Image.open(HERE / f'shots/ui_{scr}.png').convert('RGB').resize((640, 480)); d = ImageDraw.Draw(im)
    for n, x, y, w, h, src, t, note in els:
        x, y, w, h = (round(v * K) for v in (x, y, w, h)); out.append(dict(id=f'{scr}.{n}', screen=scr, x=x, y=y, w=w, h=h, source=src, text=t, note=note))
        d.rectangle((x, y, x + w, y + h), outline=(0, 255, 0)); b = d.textbbox((x + 2, y + 1), n, font=f); d.rectangle(b, fill=(0, 0, 0)); d.text((x + 2, y + 1), n, font=f, fill=(0, 255, 0))
    im.save(HERE / f'labelled/{scr}.png')
(HERE / 'ui_elements.json').write_text(json.dumps(dict(screen=[640, 480], build='0.1.0', elements=out), indent=1), encoding='utf-8'); print(len(out), 'elements')
