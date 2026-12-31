#!/usr/bin/env python3
"""Read-only BPS/IPS footprint inspection without ROMs. No patch payload printed."""
import argparse
import hashlib
import json
import pathlib
import struct
from build_patches import GuardError, crc, read_number

MAX=64*1024*1024
def merged(ranges):
    out=[]
    for start,end in sorted(ranges):
        if start>=end: continue
        if out and start<=out[-1][1]:
            out[-1][1]=max(out[-1][1],end)
        else: out.append([start,end])
    return out

def inspect_bps(patch):
    if len(patch)<19 or patch[:4]!=b"BPS1": raise GuardError("Invalid BPS magic or length")
    stop=len(patch)-12
    sc,tc,pc=struct.unpack_from("<III",patch,stop)
    if crc(patch[:-4])!=pc: raise GuardError("Corrupt BPS patch CRC")
    ss,p=read_number(patch,4,stop); ts,p=read_number(patch,p,stop); ms,p=read_number(patch,p,stop)
    p+=ms
    if not (0<=ss<=MAX and 0<=ts<=MAX and p<=stop): raise GuardError("BPS input exceeds bounds")
    target=sr=tr=0; ranges=[]; counts=[0]*4; actions=0
    while p<stop:
        a,p=read_number(patch,p,stop); n=(a>>2)+1; op=a&3
        actions+=1
        if target+n>ts: raise GuardError("BPS target overrun")
        counts[op]+=n
        if op==0:
            if target+n>ss: raise GuardError("BPS source read overrun")
        elif op==1:
            if p+n>stop: raise GuardError("BPS literal overrun")
            ranges.append((target,target+n)); p+=n
        else:
            a,p=read_number(patch,p,stop); delta=-(a>>1) if a&1 else a>>1
            if op==2:
                sr+=delta
                if sr<0 or sr+n>ss: raise GuardError("BPS source copy overrun")
                if sr!=target: ranges.append((target,target+n))
                sr+=n
            else:
                tr+=delta
                if tr<0 or tr>=target: raise GuardError("BPS invalid target copy")
                ranges.append((target,target+n)); tr+=n
        target+=n
    if p!=stop or target!=ts: raise GuardError("BPS target length mismatch")
    return {"format":"BPS","source_size":ss,"target_size":ts,"source_crc32_claim":f"{sc:08X}",
            "target_crc32_claim":f"{tc:08X}","patch_crc32_valid":True,"action_count":actions,
            "action_bytes":dict(zip(("SourceRead","TargetRead","SourceCopy","TargetCopy"),counts)),
            "potential_write_ranges":merged(ranges),"removed_tail":[ts,ss] if ts<ss else None,
            "caveat":"Source/target CRC claims cannot be independently validated without ROM bytes. Potential writes are conservative, not exact differences. Relocated copies and literals may be unchanged."}

def inspect_ips(patch):
    if not patch.startswith(b"PATCH"): raise GuardError("Invalid IPS magic")
    p=5; ranges=[]; num=0
    while True:
        if p+3>len(patch): raise GuardError("Missing IPS EOF")
        if patch[p:p+3]==b"EOF":
            p+=3; break
        off=int.from_bytes(patch[p:p+3],"big"); p+=3
        if p+2>len(patch): raise GuardError("Truncated IPS length")
        length=int.from_bytes(patch[p:p+2],"big"); p+=2
        if length:
            if p+length>len(patch): raise GuardError("Truncated IPS data")
            p+=length
        else:
            if p+3>len(patch): raise GuardError("Truncated IPS RLE")
            length=int.from_bytes(patch[p:p+2],"big"); p+=3
            if length==0: raise GuardError("Zero IPS RLE")
        ranges.append((off,off+length)); num+=1
    remaining=len(patch)-p
    if remaining not in (0,3): raise GuardError("Unexpected IPS trailing bytes")
    return {"format":"IPS","record_count":num,"potential_write_ranges":merged(ranges),
            "truncate_to":int.from_bytes(patch[p:p+3],"big") if remaining else None,
            "caveat":"No source/target identity or checksum in IPS. File offsets refer to author's exact base; header/region must be independently established. Records may be unchanged."}

def inspect(patch):
    if patch.startswith(b"BPS1"): r=inspect_bps(patch)
    elif patch.startswith(b"PATCH"): r=inspect_ips(patch)
    else: raise GuardError("Only BPS1 or IPS PATCH supported")
    r["patch_sha256"]=hashlib.sha256(patch).hexdigest()
    r["ranges_are_half_open"]=True
    return r

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("patch",type=pathlib.Path)
    parser.add_argument("--header-offset",type=lambda s:int(s,0),default=0,
                        help="Compare against range in known headerless file coordinate space, only after proof")
    parser.add_argument("--range",action="append",default=[],metavar="START:END",
                        help="Half-open range to compare, e.g. 0x1000:0x1020; no automatic assumptions")
    args=parser.parse_args()
    try:
        if args.patch.stat().st_size>MAX: raise GuardError("Patch exceeds size limit")
        r=inspect(args.patch.read_bytes())
        if args.header_offset<0: raise GuardError("Negative header offset")
        overlaps=[]
        for v in args.range:
            a,b=map(lambda x:int(x,0),v.split(":"))
            if not (0<=a<b): raise GuardError("Invalid comparison range")
            a+=args.header_offset; b+=args.header_offset
            for x,y in r["potential_write_ranges"]:
                if a<y and x<b: overlaps.append([max(a,x),min(b,y)])
        r["overlap_with_requested_ranges"]=merged(overlaps)
        print(json.dumps(r,indent=2))
    except (OSError,ValueError) as e:
        parser.exit(2,f"BLOCKED: {e}\n")
if __name__=="__main__": main()
