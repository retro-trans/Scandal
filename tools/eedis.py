"""Annotated R5900 disassembly of the game ELF -> work/source/elf/game.dis"""
import struct, sys, re
import capstone as C
from capstone import mips as M
d = open('work/source/elf/SCPS_150.01', 'rb').read()
OFF, VA, FSZ = 0x1000, 0x200000, struct.unpack_from('<I', d, 0x34 + 16)[0]
R = ['zero','at','v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','s0','s1','s2','s3','s4','s5','s6','s7','t8','t9','k0','k1','gp','sp','fp','ra']
def main(end):
    md = C.Cs(C.CS_ARCH_MIPS, C.CS_MODE_MIPS64 | C.CS_MODE_LITTLE_ENDIAN)
    out = []; targets = {}
    hi = {}
    for va in range(VA, end, 4):
        w = struct.unpack_from('<I', d, OFF + va - VA)[0]
        op = w >> 26; rs, rt, rd = w >> 21 & 31, w >> 16 & 31, w >> 11 & 31; imm = w & 0xffff; si = imm - 0x10000 if imm & 0x8000 else imm
        note = ''
        if op == 0x1f: t = f'sq {R[rt]}, {si:#x}({R[rs]})'
        elif op == 0x1e: t = f'lq {R[rt]}, {si:#x}({R[rs]})'
        elif op == 0x1c: t = f'mmi.{w&63:02x}.{w>>6&31:02x} {R[rd]}, {R[rs]}, {R[rt]}'
        elif op == 0 and w & 63 in (0x18, 0x19) and rd: t = f'mult {R[rd]}, {R[rs]}, {R[rt]}'
        else:
            x = next(md.disasm(struct.pack('<I', w), va), None)
            t = f'{x.mnemonic} {x.op_str}'.replace('$', '') if x else f'.word {w:#010x}'
        if op == 0xf: hi[rt] = imm << 16
        elif op in (9, 13, 0x19) and rs in hi:
            a = (hi[rs] + si) & 0xffffffff if op != 13 else hi[rs] | imm
            note = f'{a:#x}';
            if VA <= a < VA + FSZ:
                o = OFF + a - VA; e = d.find(b'\0', o, o + 80); s = d[o:e]
                if len(s) > 2:
                    try:
                        s = s.decode('cp932')
                        if s.isprintable(): note += f' "{s}"'
                    except UnicodeDecodeError: pass
            if rt != rs: hi.pop(rt, None)
            else: hi.pop(rs)
        elif 0x20 <= op < 0x40 and rs in hi: note = f'[{(hi[rs]+si)&0xffffffff:#x}]'
        if op in (2, 3): targets.setdefault((w & 0x3ffffff) << 2, []).append(va)
        if w == 0x03e00008: hi.clear()
        out.append((va, w, t, note))
    with open('work/source/elf/game.dis', 'w', encoding='utf-8') as f:
        for va, w, t, n in out:
            if va in targets:
                c = targets[va]; f.write(f'\n; ---- sub_{va:x}  callers: {" ".join("%x" % x for x in c[:12])}{" ..." if len(c) > 12 else ""} ({len(c)})\n')
            f.write(f'{va:x}: {w:08x}  {t}{"   ; " + n if n else ""}\n')
main(int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x400000)
