"""Tiny assembler for the R5900 integer subset used by the patch. Delay slots are explicit (no reordering)."""
import re, struct
R = {n: i for i, n in enumerate('zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split())}
R3 = dict(addu=0x21, subu=0x23, **{'and': 0x24, 'or': 0x25, 'slt': 0x2a, 'sltu': 0x2b}, daddu=0x2d, dsubu=0x2f, xor=0x26, movz=0x0a, movn=0x0b)
SHV = dict(sllv=4, srlv=6, dsllv=0x14, dsrlv=0x16); SH = dict(sll=0, srl=2, sra=3, dsll=0x38, dsrl=0x3a, dsll32=0x3c, dsrl32=0x3e)
FP3 = {'add.s': 0, 'sub.s': 1, 'mul.s': 2}
IM = dict(addiu=9, slti=0xa, sltiu=0xb, andi=0xc, ori=0xd); MEM = dict(lb=0x20, lh=0x21, lw=0x23, lbu=0x24, lhu=0x25, sb=0x28, sh=0x29, sw=0x2b, ld=0x37, sd=0x3f)
def asm(src, base, sym=None):
    """returns (bytes, labels). sym: extra symbols"""
    L = dict(sym or {}); lines = []; pc = base
    for raw in src.splitlines():
        s = raw.split('#')[0].strip()
        while (m := re.match(r'(\w+):\s*', s)): L[m[1]] = pc; s = s[m.end():]
        if s: lines.append((pc, s)); pc += 8 if s.split()[0] == 'la' else 4
    def val(x):
        x = x.strip(); m = re.match(r'%(hi|lo)\((.*)\)$', x)
        if m: v = val(m[2]); return ((v + 0x8000) >> 16) & 0xffff if m[1] == 'hi' else v & 0xffff
        return eval(x, {'__builtins__': {}}, L)
    out = bytearray()
    for pc, s in lines:
        op, _, rest = s.partition(' '); a = [x.strip() for x in rest.split(',')] if rest.strip() else []
        def br(t): d = (val(t) - pc - 4) >> 2; assert -32768 <= d < 32768; return d & 0xffff
        def im(v, lo=-32768, hi=65535): assert lo <= v <= hi, s; return v & 0xffff
        if op == 'nop': w = 0
        elif op == 'move': w = R[a[1]] << 21 | R[a[0]] << 11 | 0x2d
        elif op == 'li': w = 9 << 26 | R[a[0]] << 16 | im(val(a[1]), -32768, 32767)
        elif op == 'la':
            v = val(a[1]); out += struct.pack('<I', 0xf << 26 | R[a[0]] << 16 | ((v + 0x8000) >> 16 & 0xffff)); w = 9 << 26 | R[a[0]] << 21 | R[a[0]] << 16 | v & 0xffff
        elif op in R3: w = R[a[1]] << 21 | R[a[2]] << 16 | R[a[0]] << 11 | R3[op]
        elif op in SHV: w = R[a[2]] << 21 | R[a[1]] << 16 | R[a[0]] << 11 | SHV[op]
        elif op in SH: w = R[a[1]] << 16 | R[a[0]] << 11 | (val(a[2]) & 31) << 6 | SH[op]
        elif op in IM: w = IM[op] << 26 | R[a[1]] << 21 | R[a[0]] << 16 | im(val(a[2]))
        elif op == 'lui': w = 0xf << 26 | R[a[0]] << 16 | im(val(a[1]))
        elif op in MEM: m = re.match(r'(.*)\((\w+)\)$', a[1]); w = MEM[op] << 26 | R[m[2]] << 21 | R[a[0]] << 16 | im(val(m[1] or '0'))
        elif op in ('beq', 'bne'): w = (4 if op == 'beq' else 5) << 26 | R[a[0]] << 21 | R[a[1]] << 16 | br(a[2])
        elif op == 'b': w = 4 << 26 | br(a[0])
        elif op in ('beqz', 'bnez'): w = (4 if op == 'beqz' else 5) << 26 | R[a[0]] << 21 | br(a[1])
        elif op in ('blez', 'bgtz'): w = (6 if op == 'blez' else 7) << 26 | R[a[0]] << 21 | br(a[1])
        elif op in ('bltz', 'bgez'): w = 1 << 26 | R[a[0]] << 21 | (op == 'bgez') << 16 | br(a[1])
        elif op in ('j', 'jal'): w = (2 if op == 'j' else 3) << 26 | (val(a[0]) >> 2 & 0x3ffffff)
        elif op == 'jr': w = R[a[0]] << 21 | 8
        elif op in FP3: d, x, y = (int(r[1:]) for r in a); w = 0x46000000 | y << 16 | x << 11 | d << 6 | FP3[op]
        elif op == 'mov.s': w = 0x46000000 | int(a[1][1:]) << 11 | int(a[0][1:]) << 6 | 6
        elif op == 'mtc1': w = 0x44800000 | R[a[0]] << 16 | int(a[1][1:]) << 11
        elif op == '.word': w = val(a[0])
        else: raise ValueError('unknown op ' + s)
        out += struct.pack('<I', w & 0xffffffff)
    return bytes(out), L
