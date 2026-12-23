"""Named addresses of the game (SCPS-15001) and of the English patch. Documented in docs/debug_tools.md."""
GP = 0x420ff0
P_TEXT = GP - 0x7b34      # -> text/choice screen object
P_SCENE = GP - 0x7ac8     # -> script manager
LOG = 0x218               # text screen + LOG: subtitle/backlog object {cells, capacity, write index, ...}
CHOICES = 0x324           # text screen + CHOICES: 16-byte string objects of the choice lines
SCENE_REQ = 0x10a4b8      # script manager: (scene << 8 | entry); non-zero makes the main loop jump there
SCENE_CUR = 0x10a4bc
SCENE_CODE = 0x10a4c4     # 15 pointers: code of DEMO, SCN001..SCN00D, ENDING (all scripts are loaded at boot)
SCENE_STR = 0x10a500      # 15 pointers: string pool of the same scripts
OPT_TEXT = 0x100084       # Option > Text: 1 = subtitles on
SCRIPTS = ['DEMO', *['SCN%03X' % i for i in range(1, 14)], 'ENDING']
CELL = 6                  # text cell: u16 code, u16 flags, s8 colour, s8 style
