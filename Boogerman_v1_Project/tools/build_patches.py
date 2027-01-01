#!/usr/bin/env python3
"""Guarded fixed-size cartridge BPS builder for Boogerman: Redone. No ROMs are emitted.
CP00: manifests intentionally blocked until verified traces and code exist.
Standard library only. Original tool, not a modified game or emulator.
"""
import argparse
import hashlib
import json
import pathlib
import shutil
import struct
import tempfile
import zlib

SIZE = 0x300000
BASES = {
    "genesis": {"crc32": "1A7A2BEC", "sha1": "bb1d23ca4c48d37bf3170d320cc30bfbc2acdfff"},
    "genesis-europe": {"crc32": "DBC4340C", "sha1": "4fd33eeaf1e804d005793a6e1185122fd7e9a751"},
    "snes": {"crc32": "1899AAFF", "sha1": "aa6afbec0c111943df266f93143aa1082659070e"},
    "snes-europe": {"crc32": "4328BD1B", "sha1": "d8c904ead121d4d8d46dc4495e3fd2b2a91b7b62"},
}
GENESIS_BASES = frozenset(("genesis", "genesis-europe"))
MODULES = ("H", "V", "R")
STATES = {"clean": (), "H": ("H",), "HV": ("H","V"), "R": ("R",),
          "HR": ("H","R"), "HVR": ("H","V","R")}
NAMES = {"HR": "Main", "H": "Healthbar_Only", "HV": "Healthbar_with_Default_Health_Cape",
         "R": "Gameplay_Rebalanced", "HVR": "Main_with_Default_Health_Cape"}
ROUTES = [("clean", x, NAMES[x]) for x in NAMES]
ROUTES += [("H","HR","Rebalanced_Addon_for_Healthbar_Only"),
           ("HV","HVR","Rebalanced_Addon_for_Healthbar_with_Default_Health_Cape"),
           ("R","HR","Healthbar_Only_Addon_for_Rebalanced"),
           ("R","HVR","Healthbar_and_Default_Health_Cape_Addon_for_Rebalanced"),
           ("H","HV","Default_Health_Cape_for_Healthbar_Only"),
           ("HR","HVR","Default_Health_Cape_for_Main")]
HUD_MODULES = ("H", "V")
HUD_STATES = {state: STATES[state] for state in ("clean", "H", "HV")}
HUD_ROUTES = (
    ("clean", "H", "Main"),
    ("clean", "HV", "Main_with_Default_Health_Cape"),
    ("H", "HV", "Default_Health_Cape_for_Main"),
)

class GuardError(ValueError):
    pass

def crc(data):
    return zlib.crc32(data) & 0xffffffff

def hashes(data):
    return {"size": len(data), "crc32": f"{crc(data):08X}",
            "sha1": hashlib.sha1(data).hexdigest(),
            "sha256": hashlib.sha256(data).hexdigest()}

def verify_identity(data, platform):
    h = hashes(data)
    if len(data) != SIZE or any(h[k] != v for k,v in BASES[platform].items()):
        raise GuardError(f"Wrong canonical ROM for {platform}: {h}. No conversion performed.")
    return h

def checksum_ranges(platform):
    return ((0x18e,0x190),) if platform in GENESIS_BASES else ((0xffdc,0xffe0),)

def checksum_value(data, platform):
    if len(data) != SIZE:
        raise GuardError("Checksum routine supports only canonical 3 MiB images")
    if platform in GENESIS_BASES:
        return sum(x[0] for x in struct.iter_unpack(">H", data[0x200:])) & 0xffff
    # 24-Mbit HiROM mirror: the last 1 MiB is repeated in a 4-MiB mapping;
    # checksum/complement byte contributions total 0x1FE.
    b = bytearray(data)
    b[0xffdc:0xffe0] = bytes.fromhex("ffff0000")
    return (sum(b[:0x200000]) + 2*sum(b[0x200000:])) & 0xffff

def header_status(data, platform):
    v = checksum_value(data,platform)
    if platform in GENESIS_BASES:
        stored=struct.unpack_from(">H",data,0x18e)[0]
        return {"stored":f"{stored:04X}","calculated":f"{v:04X}","valid":stored==v}
    inv,stored=struct.unpack_from("<HH",data,0xffdc)
    return {"stored":f"{stored:04X}","complement":f"{inv:04X}","calculated":f"{v:04X}",
            "valid":stored==v and (stored^inv)==0xffff}

def finalize(data, platform):
    b=bytearray(data)
    v=checksum_value(b,platform)
    if platform in GENESIS_BASES: struct.pack_into(">H",b,0x18e,v)
    else: struct.pack_into("<HH",b,0xffdc,v^0xffff,v)
    assert header_status(b,platform)["valid"]
    return bytes(b)

def load_manifests(folder, platform, modules=MODULES):
    return [json.loads((folder / f"{m}.json").read_text()) for m in modules]

def integer(value):
    if isinstance(value,bool): raise GuardError("Boolean offset")
    if isinstance(value,int): return value
    if isinstance(value,str): return int(value,0)
    raise GuardError("Offset must be integer or 0x-prefixed string")

def checked_edits(base, platform, manifests, required=MODULES):
    required=set(required)
    if not required or not required.issubset(MODULES) or ("V" in required and "H" not in required):
        raise GuardError("Invalid module selection; V requires H")
    by_module={}
    occupied=[]
    for man in manifests:
        name=man.get("module")
        if name not in required or name in by_module or man.get("platform")!=platform:
            raise GuardError("Invalid or duplicate module/platform")
        if man.get("status")!="verified" or man.get("base_crc32")!=BASES[platform]["crc32"]:
            raise GuardError(f"{name}: pending or wrong base; no patch generated")
        if not isinstance(man.get("edits"),list) or not man["edits"]:
            raise GuardError(f"{name}: no verified edits")
        if not isinstance(man.get("review"),str) or not man["review"].strip():
            raise GuardError(f"{name}: missing review record")
        rows=[]
        for row in man["edits"]:
            for k in ("purpose","trace_id","qa_id"):
                if not isinstance(row.get(k),str) or not row[k].strip():
                    raise GuardError(f"{name}: missing {k}")
            p=integer(row["offset"])
            a=bytes.fromhex(row["expected"])
            b=bytes.fromhex(row["replacement"])
            end=p+len(a)
            if not a or len(a)!=len(b) or p<0 or end>len(base) or a==b:
                raise GuardError(f"{name}: invalid/no-op fixed-size edit at {p:#x}")
            # Header metadata is read-only here, except checksum finalizer.
            hdr=(0x000,0x200) if platform in GENESIS_BASES else (0xffc0,0x10000)
            if p<hdr[1] and end>hdr[0]:
                raise GuardError(f"{name}: header/vector region reserved at {p:#x}")
            if base[p:end]!=a:
                raise GuardError(f"{name}: original byte guard mismatch at {p:#x}")
            if any(p<qend and end>q for q,qend,_ in occupied):
                raise GuardError(f"{name}: overlapping edit at {p:#x}")
            occupied.append((p,end,name))
            rows.append((p,a,b,row))
        by_module[name]=rows
    if set(by_module)!=required: raise GuardError(f"Missing required manifests: {sorted(required-set(by_module))}")
    return by_module

def compose(base, platform, edits, modules):
    out=bytearray(base)
    for m in modules:
        for p,a,b,_ in edits[m]:
            if out[p:p+len(a)]!=a: raise GuardError(f"Composition guard failed at {p:#x}")
            out[p:p+len(a)]=b
    return finalize(out,platform) if modules else bytes(base)

def bps_number(v):
    if v<0: raise GuardError("Negative BPS number")
    out=bytearray()
    while True:
        x=v&0x7f
        v>>=7
        if v==0:
            out.append(x|0x80); return bytes(out)
        out.append(x); v-=1

def read_number(b,p,stop=None):
    if stop is None: stop=len(b)
    v=0; shift=1
    for _ in range(10):
        if p>=stop or p>=len(b): raise GuardError("Truncated BPS number")
        x=b[p]; p+=1
        v+=(x&0x7f)*shift
        if x&0x80: return v,p
        shift<<=7; v+=shift
    raise GuardError("Overlong BPS number")

def bps_make(source,target,metadata=b""):
    # Conservative SourceRead and TargetRead, fixed size only.
    if len(source)!=len(target): raise GuardError("Fixed-size encoder only")
    b=bytearray(b"BPS1")
    b+=bps_number(len(source))+bps_number(len(target))+bps_number(len(metadata))+metadata
    p=0
    while p<len(target):
        equal=source[p]==target[p]
        q=p+1
        while q<len(target) and (source[q]==target[q])==equal: q+=1
        b+=bps_number(((q-p-1)<<2) | (0 if equal else 1))
        if not equal: b+=target[p:q]
        p=q
    b+=struct.pack("<II",crc(source),crc(target)); b+=struct.pack("<I",crc(b))
    return bytes(b)

def bps_apply(source, patch):
    if len(patch)<16 or patch[:4]!=b"BPS1": raise GuardError("Invalid BPS magic")
    sc,tc,pc=struct.unpack_from("<III",patch,len(patch)-12)
    if crc(patch[:-4])!=pc or crc(source)!=sc: raise GuardError("BPS source/patch CRC mismatch")
    stop=len(patch)-12
    ss,p=read_number(patch,4,stop); ts,p=read_number(patch,p,stop); ms,p=read_number(patch,p,stop)
    p+=ms
    if ss!=len(source) or p>stop or ts>SIZE: raise GuardError("BPS size mismatch or resource limit")
    out=bytearray(); sr=tr=0
    while p<stop:
        v,p=read_number(patch,p,stop); n=(v>>2)+1; action=v&3
        if len(out)+n>ts: raise GuardError("BPS output overrun")
        if action==0: # SourceRead
            a=len(out)
            if a+n>len(source): raise GuardError("BPS source read overrun")
            out+=source[a:a+n]
        elif action==1:
            if p+n>stop: raise GuardError("BPS literal overrun")
            out+=patch[p:p+n]; p+=n
        else:
            v,p=read_number(patch,p,stop)
            d=-(v>>1) if v&1 else v>>1
            if action==2:
                sr+=d
                if sr<0 or sr+n>len(source): raise GuardError("BPS source copy overrun")
                out+=source[sr:sr+n]; sr+=n
            else:
                tr+=d
                for _ in range(n):
                    if tr<0 or tr>=len(out): raise GuardError("BPS target copy overrun")
                    out.append(out[tr]); tr+=1
    if p!=stop or len(out)!=ts or crc(out)!=tc: raise GuardError("BPS target mismatch")
    return bytes(out)

def make_development(rom, platform, manifolder, out, state):
    """One clean-to-state development patch; all active modules still guarded."""
    if state not in NAMES: raise GuardError("Invalid development state")
    base=rom.read_bytes()
    identity=verify_identity(base,platform)
    if out.exists(): raise GuardError("Output exists; use a fresh directory")
    modules=STATES[state]
    changes=checked_edits(base,platform,load_manifests(manifolder,platform,modules),required=modules)
    target=compose(base,platform,changes,modules)
    patch=bps_make(base,target,f"Boogerman Redone {platform} development only {state}".encode())
    if bps_apply(base,patch)!=target: raise GuardError("Development roundtrip failed")
    report={"platform":platform,"state":state,"status":"DEVELOPMENT_ONLY",
            "warning":"Not release-ready; incomplete module coverage and gameplay QA",
            "base":identity,"target":hashes(target),"patch":hashes(patch)}
    out.parent.mkdir(parents=True,exist_ok=True)
    stage=pathlib.Path(tempfile.mkdtemp(prefix=".boogerman-dev-",dir=out.parent))
    try:
        (stage/f"Boogerman_Redone_{platform}_{state}_DEVELOPMENT_ONLY.bps").write_bytes(patch)
        (stage/"development_report.json").write_text(json.dumps(report,indent=2)+"\n")
        if out.exists(): raise GuardError("Output appeared during build")
        stage.rename(out)
    finally:
        if stage.exists(): shutil.rmtree(stage)
    return report

def make_release(rom, platform, manifolder, out):
    return _build_release(rom, platform, manifolder, out, MODULES, STATES, ROUTES)


def make_hud_release(rom, platform, manifolder, out, *, version="1.0"):
    """Build the complete HUD release and its optional cape variants."""
    return _build_release(rom, platform, manifolder, out, HUD_MODULES, HUD_STATES, HUD_ROUTES, version=version)


def _build_release(rom, platform, manifolder, out, modules, states, routes, *, version="1.0"):
    parts = version.split(".")
    if len(parts) != 2 or any(not part.isascii() or not part.isdecimal() for part in parts):
        raise GuardError("Expected a numeric major.minor version")
    base=rom.read_bytes()
    h=verify_identity(base,platform)
    if out.exists(): raise GuardError("Output exists; use a fresh directory")
    m=load_manifests(manifolder,platform,modules)
    changes=checked_edits(base,platform,m,required=modules)
    targets={k:compose(base,platform,changes,v) for k,v in states.items()}
    report={"platform":platform,"base":h,"base_header":header_status(base,platform),
            "modules": list(modules),
            "warning":"Build integrity only; gameplay and independent patcher QA still required",
            "states":{k:{"hashes":hashes(v),"header":header_status(v,platform)} for k,v in targets.items()},
            "ranges":[{"module":k,"offset":f"0x{p:06X}","length":len(a),"trace_id":r["trace_id"],
                       "qa_id":r["qa_id"],"purpose":r["purpose"]}
                      for k,rs in changes.items() for p,a,b,r in rs],"patches":[]}
    if "R" in modules:
        # Verify the original cross-family composition orders.
        for pair in (("H","R"),("R","H"),("H","V","R"),("R","H","V")):
            expected=targets["HVR" if "V" in pair else "HR"]
            if compose(base,platform,changes,pair)!=expected:
                raise GuardError("Composition not equivalent")
    out.parent.mkdir(parents=True,exist_ok=True)
    stage=pathlib.Path(tempfile.mkdtemp(prefix=".boogerman-build-",dir=out.parent))
    try:
        for frm,to,label in routes:
            name=f"Boogerman_Redone_{platform}_{label}_v{version}.bps"
            patch=bps_make(targets[frm],targets[to],f"Boogerman Redone {platform} v{version} {frm} to {to}".encode())
            if bps_apply(targets[frm],patch)!=targets[to]: raise GuardError("Roundtrip failed")
            (stage/name).write_bytes(patch)
            report["patches"].append({"file":name,"from":frm,"to":to,"patch":hashes(patch),
                                      "source_crc":hashes(targets[frm])["crc32"],
                                      "target_crc":hashes(targets[to])["crc32"]})
        (stage/"build_report.json").write_text(json.dumps(report,indent=2)+"\n")
        if modules == HUD_MODULES:
            payloads = {(p["from"], p["to"]): (stage / p["file"]).read_bytes()
                        for p in report["patches"]}
            patched = bps_apply(base, payloads["clean", "H"])
            if bps_apply(patched, payloads["H", "HV"]) != bps_apply(base, payloads["clean", "HV"]):
                raise GuardError("Default Health Cape routes produce different images")
        # A directory collision is guarded; never overwrite existing output.
        if out.exists(): raise GuardError("Output appeared during build")
        stage.rename(out)
    finally:
        if stage.exists(): shutil.rmtree(stage)
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--platform",required=True,choices=BASES)
    parser.add_argument("--rom",required=True,type=pathlib.Path)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--verify-only",action="store_true")
    mode.add_argument("--dev-state",choices=NAMES,help="Build a guarded, labeled development-only patch")
    mode.add_argument("--hud-release", action="store_true",
                      help="Build the complete HUD-only release with the optional Default Health Cape")
    parser.add_argument("--manifests",type=pathlib.Path)
    parser.add_argument("--out",type=pathlib.Path)
    args=parser.parse_args()
    try:
        if args.verify_only:
            b=args.rom.read_bytes()
            print(json.dumps({"identity":verify_identity(b,args.platform),
                              "internal_header":header_status(b,args.platform)},indent=2))
        else:
            if not args.out: parser.error("--out is required unless --verify-only")
            d=args.manifests or pathlib.Path(__file__).resolve().parents[1]/"manifests"/args.platform
            if args.dev_state:
                report=make_development(args.rom,args.platform,d,args.out,args.dev_state)
                print(json.dumps({"platform":report["platform"],"state":report["state"],"status":report["status"],"out":str(args.out)}))
            else:
                build = make_hud_release if args.hud_release else make_release
                report=build(args.rom,args.platform,d,args.out)
                print(json.dumps({"platform":report["platform"],"patches":len(report["patches"]),"out":str(args.out)}))
    except (GuardError,OSError,ValueError,KeyError,TypeError) as e:
        parser.exit(2,f"BLOCKED: {e}\n")

if __name__=="__main__":
    main()
