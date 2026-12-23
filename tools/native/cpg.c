/* CPG (PCG type 1) codec, reversed from SCPS_150.01 sub_2032a0. */
#include <string.h>
#include <stdlib.h>
#ifdef _WIN32
#define EXP __declspec(dllexport)
#else
#define EXP
#endif
typedef unsigned char u8;
static const u8 *P,*E; static int bitn; static int over;
static int bit(void){ int b=0; if(P<E) b=(*P>>(7-bitn))&1; else over=1; if(++bitn==8){bitn=0;P++;} return b; }
static int bits(int n){ int v=0; while(n--) v=v<<1|bit(); return v; }
/* returns bytes consumed, or -1 on error */
EXP int cpg_dec(const u8*in,int inlen,u8*out,int outlen,int unit,int wrap){
  static int dp[512],dl[512]; int o=0,s=0,ib=1,i; P=in;E=in+inlen;bitn=0;over=0;
  for(i=0;i<unit;i++) out[o++]=bits(8);
  dp[0]=0; dl[0]=1;
  while(o<outlen){
    int src,len;
    if(!bit()){ i=bits(ib); src=dp[i]; len=dl[i]; }
    else { int b=bit(); if(++s==wrap) s=0;
      if(b){ i=bits(ib); len=bits(4); src=dp[i]; dp[s]=src; dl[s]=len; }
      else { int k; if(o+unit>outlen) return -1; for(k=0;k<unit;k++) out[o+k]=bits(8); dp[s]=o; dl[s]=1; o+=unit; src=-1; len=0; }
      ib=1; if(s>=2){ int v=2; do{ v<<=1; ib++; }while(s>=v); }
    }
    if(src>=0) while(len-- && o<outlen){ int k; for(k=0;k<unit;k++) out[o+k]=out[src+k]; o+=unit; src+=unit; }
    if(over) return -1;
  }
  return (int)(P-in)+(bitn?1:0);
}
