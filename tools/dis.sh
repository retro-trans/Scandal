#!/bin/bash
# usage: tools/dis.sh start end   (hex) - prints the annotated listing without opcode bytes
awk -v a="$1" -v b="$2" '/^;/{h=$0;next}{split($1,x,":"); if(length(x[1])==6 && (x[1]"")>=(a"") && (x[1]"")<(b"")){if(h!=""){print h;h=""} print x[1] ": " substr($0,18)}}' "$(dirname "$0")/../work/source/elf/game.dis" | grep -v 'nop $'
