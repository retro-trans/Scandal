"""VWF engine: resident code + font placed right after .bss; the heap start is moved up behind it."""
import struct
from eeasm import asm
from font import tables
RESERVE = 0xc000         # fixed size, so the heap start (and save states) stay the same between builds
BASE = 0x650e80          # first aligned address after .bss end 0x650e64
DISCLAIMER_W = 440       # centred, drawn at 1:1
THANKS_W = 456           # all seven rows use the same horizontal scale beside the portrait
CODE = r'''
# blit16(a0 line, a1 pen px, a2 src, a3 src stride): draws a 16 px wide, 26 row, 4bpp glyph into a 640 px (320 byte) line. Where it meets
# the glyph before it, the larger pixel value stays (letters are above shadow values), so shadows never cut into letters
blit16: srl t0, a1, 4
 sll t0, t0, 3
 addu a0, a0, t0
 andi t1, a1, 15
 sll t1, t1, 2
 li t2, 63
 subu t2, t2, t1
 lui t8, 0x0f0f
 ori t8, t8, 0x0f0f
 dsll32 t9, t8, 0
 or t8, t8, t9
 lui t9, 0x4040
 ori t9, t9, 0x4040
 dsll t9, t9, 1
 dsll32 t3, t9, 0
 or t9, t9, t3
 li t3, 26
b16l: ld a1, 0(a2)
 dsllv t4, a1, t1
 beqz t4, ba9
 ld t5, 0(a0)
 beqz t5, ba8
 and v0, t4, t8
 and v1, t5, t8
 or t6, v0, t9
 dsubu t6, t6, v1
 and t6, t6, t9
 dsrl t7, t6, 7
 dsubu t6, t6, t7
 xor v0, v0, v1
 and v0, v0, t6
 xor t7, v0, v1
 dsrl v0, t4, 4
 dsrl v1, t5, 4
 and v0, v0, t8
 and v1, v1, t8
 or t6, v0, t9
 dsubu t6, t6, v1
 and t6, t6, t9
 dsrl t4, t6, 7
 dsubu t6, t6, t4
 xor v0, v0, v1
 and v0, v0, t6
 xor v0, v0, v1
 dsll v0, v0, 4
 or t4, v0, t7
ba8: sd t4, 0(a0)
ba9: dsrl t4, a1, 1
 dsrlv t4, t4, t2
 beqz t4, bb9
 ld t5, 8(a0)
 beqz t5, bb8
 and v0, t4, t8
 and v1, t5, t8
 or t6, v0, t9
 dsubu t6, t6, v1
 and t6, t6, t9
 dsrl t7, t6, 7
 dsubu t6, t6, t7
 xor v0, v0, v1
 and v0, v0, t6
 xor t7, v0, v1
 dsrl v0, t4, 4
 dsrl v1, t5, 4
 and v0, v0, t8
 and v1, v1, t8
 or t6, v0, t9
 dsubu t6, t6, v1
 and t6, t6, t9
 dsrl t4, t6, 7
 dsubu t6, t6, t4
 xor v0, v0, v1
 and v0, v0, t6
 xor v0, v0, v1
 dsll v0, v0, 4
 or t4, v0, t7
bb8: sd t4, 8(a0)
bb9: addu a2, a2, a3
 addiu t3, t3, -1
 bnez t3, b16l
 addiu a0, a0, 320
 jr ra
 nop
# advance(a0 code) -> v0 px
advance: addiu v1, a0, -32
 sltiu v0, v1, 96
 beqz v0, advfull
 la t0, WIDTHS
 addu t0, t0, v1
 jr ra
 lbu v0, 0(t0)
advfull: jr ra
 li v0, 24
# putc(a0 line, a1 pen, a2 code) -> v0 advance. Full-width Latin letters, digits and ! use the same glyphs, centred in 24 px
putc: addiu sp, sp, -0x40
 sd ra, 0(sp)
 sd s0, 8(sp)
 sd s1, 16(sp)
 sd s2, 24(sp)
 sd s3, 32(sp)
 move s1, a0
 move s2, a1
 addiu v1, a2, -32
 sltiu v0, v1, 96
 beqz v0, pfull
 la t0, WIDTHS
 addu t0, t0, v1
 lbu s0, 0(t0)
pdraw: la t0, STRIPNO
 addu t0, t0, v1
 lbu t1, 0(t0)
 lbu s3, 1(t0)
 subu s3, s3, t1
 sll t2, t1, 4
 sll t3, t1, 6
 addu t2, t2, t3
 sll t3, t1, 7
 addu t2, t2, t3
 la a2, GLYPHS
 addu a2, a2, t2
 jal blit16
 li a3, 8
 slti v0, s3, 2
 bnez v0, pret
 move a0, s1
 jal blit16
 addiu a1, s2, 16
pret: move v0, s0
 ld ra, 0(sp)
 ld s0, 8(sp)
 ld s1, 16(sp)
 ld s2, 24(sp)
 ld s3, 32(sp)
 jr ra
 addiu sp, sp, 0x40
pfull: li s0, 24
 srl t0, a2, 8
 andi t1, a2, 0xff
 ori t2, zero, 0x8149
 beq a2, t2, pf2
 li v1, 1
 li t2, 0x82
 bne t0, t2, pret
 slti t2, t1, 0x7a
 bnez t2, pf1
 addiu v1, t1, -0x3f
 addiu v1, t1, -0x40
pf1: sltiu v0, v1, 96
 beqz v0, pret
pf2: la t0, WIDTHS
 addu t0, t0, v1
 lbu t0, 0(t0)
 subu t0, s0, t0
 srl t0, t0, 1
 addu s2, s2, t0
 b pdraw
 move a1, s2
# line(a0 buffer, a1 cell ptr, a2 ring base (0 = plain string), a3 colour cells or 0, t0 start pen, t1 pen limit) -> v0 end pen
line: addiu sp, sp, -0x60
 sd ra, 0(sp)
 sd s0, 8(sp)
 sd s1, 16(sp)
 sd s2, 24(sp)
 sd s3, 32(sp)
 sd s4, 40(sp)
 sd s5, 48(sp)
 sd s6, 56(sp)
 sd s7, 64(sp)
 move s0, a0
 move s1, a1
 move s2, a2
 move s3, a3
 move s4, t0
 move s5, t1
 li s6, 0
 beqz s1, lend
 nop
lnext: lhu a2, 0(s1)
 beqz a2, lend
 nop
 slt t1, s4, s5
 beqz t1, lend
 lb s7, 4(s1)
 move a0, s0
 jal putc
 move a1, s4
 addu s4, s4, v0
 beqz s3, lskip
 ori s7, s7, 0x10
lcol: slt t0, s6, s4
 beqz t0, lskip
 nop
 li t0, 552
 slt t0, s6, t0
 beqz t0, lskip
 nop
 sb s7, 0(s3)
 addiu s3, s3, 2
 b lcol
 addiu s6, s6, 24
lskip: b lnext
 addiu s1, s1, 6
lend: beqz s3, lret
 li t0, 552
 blez s4, lclr
 ori s7, s7, 0x10
 addiu t2, s4, 4
lcx: slt t1, s6, t2
 beqz t1, lclr
 slt t1, s6, t0
 beqz t1, lret
 nop
 sb s7, 0(s3)
 addiu s3, s3, 2
 b lcx
 addiu s6, s6, 24
lclr: slt t1, s6, t0
 beqz t1, lret
 nop
 sb zero, 0(s3)
 addiu s3, s3, 2
 nop
 b lclr
 addiu s6, s6, 24
lret: move v0, s4
 ld ra, 0(sp)
 ld s0, 8(sp)
 ld s1, 16(sp)
 ld s2, 24(sp)
 ld s3, 32(sp)
 ld s4, 40(sp)
 ld s5, 48(sp)
 ld s6, 56(sp)
 ld s7, 64(sp)
 jr ra
 addiu sp, sp, 0x60
# window(a0 text object, a1 buffer): 3 visible subtitle rows
window: addiu sp, sp, -0x30
 sd ra, 0(sp)
 sd s0, 8(sp)
 sd s1, 16(sp)
 sd s2, 24(sp)
 sd s3, 32(sp)
 move s0, a0
 move s1, a1
 addiu s2, a0, 0x30
 li s3, 0
wrow: sll t0, s3, 2
 addu t0, t0, s0
 lw a1, 0x10(t0)
 move a0, s1
 lw a2, 0(s0)
 move a3, s2
 li t0, 0
 jal line
 li t1, 552
 addiu s1, s1, 0x2080
 addiu s2, s2, 46
 addiu s3, s3, 1
 slti t0, s3, 3
 bnez t0, wrow
 nop
wret: ld ra, 0(sp)
 ld s0, 8(sp)
 ld s1, 16(sp)
 ld s2, 24(sp)
 ld s3, 32(sp)
 jr ra
 addiu sp, sp, 0x30
# backlog(a0 text object, a1 buffer, a2 colour cells): 17 rows
backlog: addiu sp, sp, -0x30
 sd ra, 0(sp)
 sd s0, 8(sp)
 sd s1, 16(sp)
 sd s2, 24(sp)
 sd s3, 32(sp)
 move s0, a0
 move s1, a1
 move s2, a2
 li s3, 0
grow: sll t0, s3, 2
 addu t0, t0, s0
 lw t0, 0xbc(t0)
 lw a2, 0(s0)
 sll t1, t0, 1
 sll t0, t0, 2
 addu t0, t0, t1
 addu a1, a2, t0
 move a0, s1
 move a3, s2
 li t0, 0
 jal line
 li t1, 552
 addiu s1, s1, 0x2080
 addiu s2, s2, 46
 addiu s3, s3, 1
 slti t0, s3, 17
 bnez t0, grow
 nop
 b wret
 nop
# measure(a0 string object) -> v0 px
measure: addiu sp, sp, -0x20
 sd ra, 0(sp)
 sd s0, 8(sp)
 sd s1, 16(sp)
 lw s0, 0(a0)
 li s1, 0
mloop: lhu a0, 0(s0)
 beqz a0, mend
 nop
 jal advance
 addiu s0, s0, 6
 addu s1, s1, v0
 b mloop
 nop
mend: move v0, s1
 ld ra, 0(sp)
 ld s0, 8(sp)
 ld s1, 16(sp)
 jr ra
 addiu sp, sp, 0x20
# choice(a0 string object, a1 buffer base, a2 row): centres the text in a whole number of 24 px cells and stores that count
choice: addiu sp, sp, -0x20
 sd ra, 0(sp)
 sd s0, 8(sp)
 sd s1, 16(sp)
 move s0, a0
 sll t0, a2, 13
 sll t1, a2, 7
 addu t0, t0, t1
 jal measure
 addu s1, a1, t0
 addiu v0, v0, 4
 addiu t0, v0, 23
 li t1, 0
 li t2, 24
chdiv: slt t3, t0, t2
 bnez t3, chd2
 nop
 addiu t0, t0, -24
 addiu t1, t1, 1
 b chdiv
 nop
chd2: slti t3, t1, 23
 bnez t3, chd3
 nop
 li t1, 23
chd3: sw t1, 8(s0)
 sll t0, t1, 4
 sll t1, t1, 3
 addu t0, t0, t1
 subu t0, t0, v0
 bgez t0, chd4
 nop
 li t0, 0
chd4: srl t0, t0, 1
 move a0, s1
 lw a1, 0(s0)
 li a2, 0
 li a3, 0
 jal line
 li t1, 540
 ld ra, 0(sp)
 ld s0, 8(sp)
 ld s1, 16(sp)
 jr ra
 addiu sp, sp, 0x20
# uiline(a0 string object, a1 buffer)
uiline: addiu sp, sp, -0x10
 sd ra, 0(sp)
 move t2, a0
 move a0, a1
 lw a1, 0(t2)
 li a2, 0
 li a3, 0
 li t0, 0
 jal line
 li t1, 620
 ld ra, 0(sp)
 jr ra
 addiu sp, sp, 0x10
# bigalloc(a0 bytes): string buffers were sized for Japanese; give each one 96 more 6-byte cells
bigalloc: j 0x254718
 addiu a0, a0, 576
# credlen(a0 text) -> v0 width incl. outline, in the 12 px units the game expects (it used strlen)
credlen: li t2, 0
cl1: lbu t0, 0(a0)
 beqz t0, cl9
 addiu t1, t0, -32
 sltiu v0, t1, 96
 beqz v0, clfull
 la t3, WIDTHS
 addu t3, t3, t1
 lbu t3, 0(t3)
 addu t2, t2, t3
 b cl1
 addiu a0, a0, 1
clfull: addiu t2, t2, 24
 b cl1
 addiu a0, a0, 2
cl9: addiu t2, t2, 15
 li v0, 0
cl10: slti t0, t2, 12
 bnez t0, clret
 nop
 addiu t2, t2, -12
 addiu v0, v0, 1
 b cl10
 nop
clret: jr ra
 nop
# credtext(like 0x208498; s1 = credits line): no shadow offset
credtext: sw zero, 0x68(s1)
 j 0x208498
 sw zero, 0x6c(s1)
# cellen(a0 text) -> v0 width in 24 px cells (completion rate line: the box is centred from this count)
cellen: addiu sp, sp, -0x10
 sd ra, 0(sp)
 jal credlen
 nop
 ld ra, 0(sp)
 addiu v0, v0, 1
 srl v0, v0, 1
 jr ra
 addiu sp, sp, 0x10
# logchoice(a0 log object, a1 choice object): red "Choice:" + the chosen text into the backlog
logchoice: addiu sp, sp, -0x20
 sd ra, 0(sp)
 sd s0, 8(sp)
 sd s1, 16(sp)
 sd s2, 24(sp)
 move s0, a0
 move s1, a1
 la s2, LOGTXT
lc1: lbu t0, 0(s2)
 beqz t0, lc2
 li t2, 4
 addiu t1, t0, -32
 bnez t1, lc5
 nop
 li t2, 0
lc5: lw t3, 8(s0)
 lw t4, 0(s0)
 sll t5, t3, 1
 sll t6, t3, 2
 addu t5, t5, t6
 addu t4, t4, t5
 sh t0, 0(t4)
 li t1, 32
 sh t1, 2(t4)
 sh t2, 4(t4)
 addiu t3, t3, 1
 sw t3, 8(s0)
 b lc1
 addiu s2, s2, 1
lc2: lw s1, 0(s1)
lc3: lhu t0, 0(s1)
 beqz t0, lc4
 lhu t1, 2(s1)
 lhu t2, 4(s1)
 lw t3, 8(s0)
 lw t4, 0(s0)
 sll t5, t3, 1
 sll t6, t3, 2
 addu t5, t5, t6
 addu t4, t4, t5
 sh t0, 0(t4)
 sh t1, 2(t4)
 sh t2, 4(t4)
 addiu t3, t3, 1
 sw t3, 8(s0)
 b lc3
 addiu s1, s1, 6
lc4: ld ra, 0(sp)
 ld s0, 8(sp)
 ld s1, 16(sp)
 ld s2, 24(sp)
 jr ra
 addiu sp, sp, 0x20
# highlighted choice (f12 x, f13 y, f14 width, f15 height), then the original corner function.
# It was 38/26 taller but not wider; now it grows by about the same factor both ways, around the same centre
chsel: lui at, 0x3f00
 mtc1 at, f0
 lui at, 0x3f52
 mtc1 at, f1
 mul.s f1, f15, f1
 sub.s f2, f15, f1
 mul.s f2, f2, f0
 add.s f13, f13, f2
 mov.s f15, f1
 lui at, 0x3f93
 mtc1 at, f1
 mul.s f1, f14, f1
 sub.s f2, f1, f14
 mul.s f2, f2, f0
 sub.s f12, f12, f2
 j 0x205f10
 mov.s f14, f1
# Window: look up the mode in t0, preserving ra and the game's argument registers.
# Each entry contains x (u16), left and right neighbours (u8). FREE is hidden with effects on.
wininfo: lui t1, 0x10
 lw t1, 0x98(t1)
 la t2, WINOFF
 beqz t1, wi1
 sll t0, t0, 2
 addiu t2, t2, 20
wi1: jr t9
 addu t0, t2, t0
# a1 = current mode, v1 = old mode +/- 1. Slide from the previous label.
winstep: slt t3, a1, v1
 la t9, ws1
 b wininfo
 move t0, a1
ws1: lhu t4, 0(t0)
 addu t0, t0, t3
 lbu v1, 2(t0)
 la t9, ws2
 b wininfo
 move t0, v1
ws2: lhu t3, 0(t0)
 sw v1, 0x108(s0)
 subu t4, t4, t3
 sw t4, 0x134(s0)
 jr ra
 move a1, v1
# The fifth label uses the spare cells beside STEREO/MONO in each colour bank.
winuv: li t0, 4
 bne s0, t0, wu1
 lui t0, 0x10
 lw t0, 0x98(t0)
 li v1, 168
 li t1, 252
 movz v1, t1, t0
 addiu v0, v0, 71
wu1: jr ra
 sw v1, 0x28(sp)
# The menu slide is in v0. Other rows retain their original positions.
winlabel: bnez s1, wl2
 nop
 la t9, wl1
 b wininfo
 move t0, s0
wl1: lhu v1, 0(t0)
wl2: jr ra
 addu v1, v1, v0
# v1 = cursor animation offset, a1 = original column * 84
wincursor: lw t0, 0x174(s2)
 or t0, t0, a2
 bnez t0, wc2
 nop
 la t9, wc1
 b wininfo
 lw t0, 0x108(s2)
wc1: jr ra
 lhu a1, 0(t0)
wc2: jr ra
 addiu v1, v1, 260
# Help indices 0x15 and 0x16 already belong to the next option.
helpwin: li v0, 0x15
 beq a1, v0, hwfull
 li v0, 0x16
 bne a1, v0, hw1
 nop
 la a1, SUBPTR
 b hwptr
 nop
hwfull: la a1, FULLPTR
hwptr:
 lui v0, 0x29
 addiu v0, v0, 0x5ce0
 subu a1, a1, v0
 sra a1, a1, 2
hw1: j 0x21e8a8
 nop
# leaving the option screen with Window = 3: 16:9 layout. Picture 640x320 (content 592x296) -> 726x484 at -43,-18; text 3/4 wide
winfull: li v0, 4
 beq v1, v0, winbelow
 li v0, 3
 bne v1, v0, wf9
 li v0, -43
 sw v0, 0x17c(s0)
 li v0, -18
 sw v0, 0x180(s0)
 li v0, 44
 sw v0, 0x184(s0)
 li v0, 325
 sw v0, 0x188(s0)
 li v0, 318
 sw v0, 0x190(s0)
 lui v0, 0x3f91
 ori v0, v0, 0x4b02
 sw v0, 0x194(s0)
 lui v0, 0x3fc1
 ori v0, v0, 0xbaab
 sw v0, 0x198(s0)
 lui v0, 0x3f40
 sw v0, 0x19c(s0)
 lui v0, 0x3f80
 sw v0, 0x1a0(s0)
 sw v0, 0x1a8(s0)
 lui at, 0x10
 lw v1, 0xe30(at)
 li v0, 139
 la t0, CHS1
 bnez v1, wf1
 nop
 li v0, 108
 la t0, CHS0
wf1: sw v0, 0x18c(s0)
 lw t0, 0(t0)
 sw t0, 0x1a4(s0)
wf9: j 0x22128c
 nop
# WIDE SUB: native picture and text scale. Move the movie up 24 px to fit three
# unscaled rows below it. Rejoin WIDE for choice positioning and effects.
winbelow: lui at, 0x3f80
 mtc1 at, f0
 li v0, 40
 li v1, 24
 li a0, 342
 li a1, 36
 j 0x221240
 li a2, 266
# The Auto and Log badges normally start at the bottom of the movie.
# In WIDE SUB put them in the upper black band, clear of long lines.
winstatus: lw t0, 0x78(v0)
 li t1, 4
 bne t0, t1, wsr
 lui t0, 0x4180
 sw t0, 4(sp)
wsr: j 0x20e590
 lw v0, 0xb4(v0)
# end of the script command that sets the choice position (0x21c5c8): same for the 16:9 layout
chfull: lui at, 0x10
 lw v0, 0x78(at)
 li t0, 3
 bne v0, t0, cf9
 lw v1, 0xe30(at)
 li v0, 139
 la t0, CHS1
 bnez v1, cf1
 nop
 li v0, 108
 la t0, CHS0
cf1: sw v0, 0x20(at)
 lw t0, 0(t0)
 sw t0, 0x28(at)
cf9: jr ra
 li v0, 0
CHS1: .word 0x3f233333
CHS0: .word 0x3f400000
FULLTXT: .word 0x6c6c7546
 .word 0x72635320
 .word 0x206e6565
 .word 0x3a363128
 .word 0x00002939
FULLPTR: .word FULLTXT
SUBPTR: .word SUBTXT
LOGTXT: .word 0x696f6843
 .word 0x203a6563
 .word 0x20
'''

def window_table(order, positions):
    """The save IDs remain stable even when the visible order changes."""
    entries = [0] * 5
    for i, mode in enumerate(order):
        left = order[max(0, i - 1)]
        right = order[min(i + 1, len(order) - 1)]
        entries[mode] = positions[i] | (left << 16) | (right << 24)
    return ''.join(f' .word {v:#x}\n' for v in entries)

# Leave space for STANDARD before packing the four narrower labels.
CODE += 'WINOFF:\n' + window_table([0, 1, 4, 2, 3], [254, 334, 396, 458, 520])
CODE += window_table([0, 1, 4, 3], [260, 344, 428, 512])
CODE += 'SUBTXT:\n' + ''.join(f' .word {w:#x}\n' for w, in struct.iter_unpack('<I', b'Wide, subtitles below\0'.ljust(24, b'\0')))
BUMPS = {a: 'v0' for a in (0x216c0c, 0x21dc50, 0x21dc60, 0x21dc70, 0x21dc80, 0x21dc90, 0x21dca0, 0x21dcb0, 0x21dcc0, 0x221444, 0x221480,
         0x22158c, 0x2215c4, 0x221604, 0x22163c, 0x221650, 0x221688, 0x2237dc, 0x2237f8, 0x226f1c, 0x226f90, 0x227568, 0x227588, 0x227dfc,
         0x229910, 0x229944, 0x2299fc, 0x229a18, 0x230900, 0x23091c)}
def hooks(L):
    """original address -> replacement assembly"""
    return {
        # subtitle window: replaces the per-cell blit loop 20ef98..20f0b8
        0x20ef98: 'move a0, s2\n jal window\n move a1, s6\n li s3, 3\n b 0x20f0bc\n nop',
        # backlog: replaces 20ebbc..20ecd4
        0x20ebbc: 'move a0, s2\n move a1, fp\n jal backlog\n move a2, sp\n b 0x20ecd8\n nop',
        # Subtitle and backlog quads start at U + 8/16. Match the screen span (width - 1/16)
        # at both right vertices. The game already subtracted one whole texel before shifting,
        # so add 8 + 16 - 1 instead of 8. This keeps the sampling phase across 24 px cells.
        0x211ee4: 'addiu v0, v0, 23', 0x2120e0: 'addiu v0, v0, 23',
        # Ending disclaimer: a0 controls both source and destination widths and the centring.
        0x229d78: f'li a0, {DISCLAIMER_W}',
        # 100% message: both paths draw the same rows, originally cropped at 408 or 432 px.
        # Map the entire block into x=292..611, clear of the portrait and the screen edge.
        0x229594: f'li s4, {THANKS_W}', 0x2295a4: f'li s5, {THANKS_W}',
        0x229598: 'li s3, 292', 0x229620: 'li v1, 320',
        0x229bcc: f'li s3, {THANKS_W}', 0x229bdc: f'li s4, {THANKS_W}',
        0x229bd8: 'li s2, 292', 0x229c4c: 'li v0, 320',
        # generic UI string: replaces 2082dc..208384
        0x2082dc: 'move a0, s5\n jal uiline\n move a1, s6\n b 0x208388\n nop',
        # size of the highlighted choice (both drawing paths)
        0x210cf4: 'jal chsel', 0x211160: 'jal chsel',
        # shadow: the glyphs contain outline and shadow, so one copy without offset is enough. Subtitles (the game drew five), choices, log, menus
        0x208b50: 'nop', 0x208b94: 'nop', 0x208bd8: 'nop', 0x208c1c: 'nop',
        0x208c24: 'lw v1, 0x10(sp)', 0x208c34: 'lw v0, 0x14(sp)', 0x208c3c: 'nop', 0x208c44: 'nop',
        0x210db0: 'mtc1 zero, f1', 0x210db4: 'mtc1 zero, f0', 0x211240: 'mtc1 zero, f1', 0x211244: 'mtc1 zero, f0',
        0x2087a4: 'nop', 0x2087ac: 'nop', 0x207d74: 'li v1, 0', 0x206f8c: 'jal credtext',
        # menu help lines: full width up to 24 letters (the game squeezed anything over 18)
        0x21ed68: 'addiu a1, zero, 0x18', 0x21ed70: 'slti a0, v0, 0x19', 0x21ee44: 'addiu a1, zero, 0x18', 0x21ee4c: 'slti v1, v0, 0x19',
        0x21fca0: 'addiu a1, zero, 0x18', 0x21fcac: 'slti v0, v1, 0x19', 0x22030c: 'addiu a1, zero, 0x18', 0x220314: 'slti a0, v0, 0x19',
        # Window: FULL (3) remains the last item. WIDE SUB (4) follows WIDE.
        0x2208ac: 'lw v0, 0x108(s0)\n li v1, 3\n bne v0, v1, 0x2208f8\n lw a0, -0x7be0(gp)\n jal 0x200228\n addiu a1, zero, 3\n b 0x220974\n sw zero, 0x134(s0)',
        0x220970: 'jal winstep', 0x220980: 'jal helpwin', 0x221118: 'jal helpwin', 0x21fa6c: 'li s6, 5',
        0x21fb2c: 'jal winuv', 0x21fba4: 'jal winlabel', 0x2204cc: 'jal wincursor',
        0x2211e8: 'j winfull', 0x21c624: 'j chfull', 0x20e588: 'j winstatus\n lui v0, 0x10',
        # choices: replaces the loop entered at 210280
        0x210280: 'addiu s5, s3, 1\n move a0, s0\n move a1, fp\n jal choice\n move a2, s3\n b 0x21032c\n nop',
        # wrap limit in characters -> effectively off; line breaks come from the script
        0x20f388: 'slti v0, v1, 0x7ff0', 0x20f394: 'slti v0, v1, 0x7ff0',
        # string buffers; drawn width of names, titles, help lines and credits
        0x208230: 'jal bigalloc', **{a: 'jal credlen' for a in (0x206db8, 0x215fbc, 0x21e92c, 0x224368, 0x2243b0, 0x225e08, 0x22a59c, 0x22a5a8, 0x230a6c)}, 0x228d18: 'jal cellen', 0x228d20: 'nop',
        # subtitle/backlog buffer: 0x800 -> 0x2000 cells. The game never wraps writes, it only resets at choices
        0x20ea9c: 'addiu a1, zero, 0x2000',
        # backlog entry for a choice: replaces 208f88..208ff0
        0x208f88: 'move a0, s0\n jal logchoice\n move a1, s2\n sb s3, 0xc(s0)\n sb s4, 0xd(s0)\n lw v0, 8(s0)\n move a0, s0\n b 0x209000\n li a1, 0',
        # subtitles (Option > Text) are ON by default; the original default is off
        0x217188: 'sw v1, 0x84(at)',
        # 0x5c byte written at run time into the episode names
        0x224fac: 'nop', 0x224fcc: 'nop', 0x228c90: 'nop',
        # memory card browser title: line break after 7 letters (SCANDAL) instead of 6
        0x22d688: 'addiu v0, zero, 0xe',
        # the game bumps one byte of some strings at run time (its compiler could not store 0x5c); harmless now
        **{a: f'addiu {r}, {r}, 0' for a, r in BUMPS.items()},
        # hanging indent: compare with the English opening quote instead of the Japanese bracket
        0x2090c4: "ori a1, zero, 0x7b",
        }
def blob(extra=b''):
    """-> (bytes, labels). Layout: code, widths, strip numbers, glyph strips, extra (relocated strings)"""
    gl, adv, num = tables(); al = lambda x: (x + 15) & ~15; sym = dict(WIDTHS=BASE, STRIPNO=BASE, GLYPHS=BASE)
    n = len(asm(CODE, BASE, sym)[0])
    sym['WIDTHS'] = al(BASE + n); sym['STRIPNO'] = sym['WIDTHS'] + 96; sym['GLYPHS'] = sym['STRIPNO'] + 96; sym['EXTRA'] = al(sym['GLYPHS'] + len(gl))
    code, L = asm(CODE, BASE, sym); b = bytearray(sym['EXTRA'] - BASE)
    for a, d in ((BASE, code), (sym['WIDTHS'], adv), (sym['STRIPNO'], num), (sym['GLYPHS'], gl)): b[a - BASE:a - BASE + len(d)] = d
    return bytes(b) + extra, L
def patch_elf(elf, extra=b''):
    """add the resident segment, move the heap, install hooks. elf: bytearray"""
    b, L = blob(extra); b += b'\0' * (-len(b) % 64); end = BASE + RESERVE; assert len(b) <= RESERVE
    while len(elf) % 0x1000: elf.append(0)
    off = len(elf); elf += b
    struct.pack_into('<H', elf, 0x2c, 2)
    struct.pack_into('<8I', elf, 0x34 + 32, 1, off, BASE, BASE, len(b), RESERVE, 7, 0x1000)
    o = lambda a: a - 0x200000 + 0x1000
    def put(a, w, old=None):
        if old is not None: assert struct.unpack_from('<I', elf, o(a))[0] == old, hex(a)
        elf[o(a):o(a) + len(w)] = w
    put(0x20006c, asm(f'lui a0, %hi({end})', 0)[0], 0x3c040065); put(0x200074, asm(f'addiu a0, a0, %lo({end})', 0)[0], 0x24840e64)
    put(0x40e4f4, struct.pack('<I', end), 0x650e64)      # initial sbrk pointer, initialised data of the C library
    for a, src in hooks(L).items(): put(a, asm(src, a, L)[0])
    return L, end
if __name__ == '__main__':
    b, L = blob(); print(len(b), {k: hex(v) for k, v in L.items() if k in ('window', 'line', 'putc', 'choice', 'uiline', 'GLYPHS', 'EXTRA')})
