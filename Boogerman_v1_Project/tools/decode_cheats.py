#!/usr/bin/env python3
"""Decode published Game Genie values to CPU ROM addresses; not a patcher."""
import argparse

def genesis(code):
    n=["ABCDEFGHJKLMNPRSTVWXYZ0123456789".index(c) for c in code.upper().replace("-","")]
    if len(n)!=8: raise ValueError("Expected eight symbols")
    a=(n[1]&3)<<14|n[2]<<9|(n[3]&15)<<20|(n[3]>>4)<<8|(n[4]>>1)<<16|(n[6]&7)<<5|n[7]
    d=n[0]<<3|n[1]>>2|(n[4]&1)<<12|(n[5]&1)<<15|(n[5]>>1)<<8|(n[6]>>3)<<13
    return a,d

def snes(code):
    raw=code.upper().replace("-","")
    if len(raw)!=8: raise ValueError("Expected eight symbols")
    d=int("".join(format("DF4709156BC8A23E".index(c),"X") for c in raw),16)
    a=d&0xffffff
    a=((a&0x003c00)<<10)+((a&0x00003c)<<14)+((a&0xf00000)>>8)+((a&3)<<10)+((a&0x00c000)>>6)+((a&0x0f0000)>>12)+((a&0x0003c0)>>6)
    return a,d>>24

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("platform",choices=("genesis","snes")); p.add_argument("code",nargs="+")
    a=p.parse_args()
    for code in a.code:
        addr,data=globals()[a.platform](code)
        print(f"{code} -> {addr:06X}:{data:0{4 if a.platform=='genesis' else 2}X}")
