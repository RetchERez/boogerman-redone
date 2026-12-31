#!/usr/bin/env python3
"""Compare canonicalized gameplay traces for clean vs H/HV or R vs HR/HVR.
Input CSVs must have the same emulation config and controller movie, one row
per emulated frame (including lag frames). No emulator or ROM access here.
"""
import argparse,csv,json,pathlib
FIELDS=("frame","input_mask","scene","level","logical_hp","tries","score","plungers",
        "mucous","gas","milk","chili","invulnerability","checkpoint","player_x","player_y",
        "player_vx","player_vy","camera_x","camera_y","lag","progression","gameplay_digest")
SNES_ROUTE_FIELDS = ("frame", "input", "x", "y", "hp", "mode", "lives", "plungers", "stage_data")
# Include all gameplay-owned fields necessary for the selected trace; digest is
# computed from independently validated normalized gameplay fields, not raw
# full RAM. Graphics queues, palettes, HUD buffers and private metadata excluded.
def rows(p,fields):
    with open(p,newline="") as f:
        r=csv.DictReader(f)
        if r.fieldnames is None or len(r.fieldnames)!=len(set(r.fieldnames)):
            raise ValueError("Missing/duplicate CSV headers")
        if not set(fields).issubset(r.fieldnames):
            raise ValueError(f"Missing fields: {sorted(set(fields)-set(r.fieldnames))}")
        prev=None
        for n,record in enumerate(r,2):
            if None in record or any(record.get(k) is None or (k != "input" and not record[k].strip())
                                     for k in fields):
                raise ValueError(f"Incomplete row {n}")
            frame=int(record["frame"],10)
            if frame<0 or (prev is not None and frame!=prev+1):
                raise ValueError(f"Non-consecutive frame at row {n}")
            prev=frame
            yield frame,{k:record[k].strip() for k in fields if k!="frame"}
def compare(a,b,fields=FIELDS,limit=25,*,input_field="input_mask"):
    from itertools import zip_longest
    if "frame" not in fields or input_field not in fields or len(set(fields))!=len(fields):
        raise ValueError("Unique field names with frame and controller input required")
    diffs=[]; mismatch=0; compared=0
    for left,right in zip_longest(rows(a,fields),rows(b,fields)):
        if left is None or right is None: raise ValueError("Trace lengths differ")
        if left[0]!=right[0]: raise ValueError("Trace start/frame alignment differs")
        frame,l=left; _,r=right; compared+=1
        if l[input_field]!=r[input_field]: raise ValueError(f"Input mismatch at frame {frame}")
        change={k:[l[k],r[k]] for k in l if l[k]!=r[k]}
        if change:
            mismatch+=1
            if len(diffs)<limit: diffs.append({"frame":frame,"differences":change})
    if compared==0: raise ValueError("Empty traces")
    return {"frames_compared":compared,"frames_mismatched":mismatch,
            "first_differences":diffs,"fields_compared":list(fields),
            "passes_selected_trace":mismatch==0,
            "caveat":"Equality of selected normalized fields only; verify field ownership, emulator/config and input movie, plus visual and timing tests independently."}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline",type=pathlib.Path);p.add_argument("candidate",type=pathlib.Path)
    p.add_argument("--limit",type=int,default=25)
    p.add_argument("--snes-route",action="store_true",help="Compare CSVs from release_route_snes.py")
    a=p.parse_args()
    try:
        if a.limit<0: raise ValueError("negative limit")
        if a.snes_route:
            result=compare(a.baseline,a.candidate,SNES_ROUTE_FIELDS,a.limit,input_field="input")
        else:
            result=compare(a.baseline,a.candidate,limit=a.limit)
        print(json.dumps(result,indent=2))
    except (OSError,ValueError) as e: p.exit(2,f"BLOCKED: {e}\n")
    if not result["passes_selected_trace"]: p.exit(1,"TRACE DIFFERENCE\n")
if __name__=="__main__": main()
