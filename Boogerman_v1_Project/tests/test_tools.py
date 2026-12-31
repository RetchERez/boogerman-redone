import copy
import json
import pathlib
import struct
import sys
import unittest
from unittest.mock import patch
import zlib

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"tools"))
import build_patches as b
import decode_cheats as d
import inspect_patch as ip
import compare_traces as ct
import healthbar_tiles as ht
import heart_pickup_tiles as hp
import csv
import tempfile

def fake_manifests(platform):
    return [{"module":m,"platform":platform,"status":"verified","base_crc32":b.BASES[platform]["crc32"],
             "review":"synthetic test only","edits":[{"offset":0x2000+i*4,"expected":"000000",
             "replacement":"010203","purpose":"test","trace_id":"SYNTH","qa_id":"SYNTH"}]}
            for i,m in enumerate(b.MODULES)]

class Tests(unittest.TestCase):
    def test_heart_pickup_matches_native_extent(self):
        for sprite, expected in ((hp.HEART_24, (1, 0, 23, 23)),
                                 (hp.HEART_16, (1, 0, 15, 15)),
                                 (hp.HEART_8, (0, 0, 7, 7))):
            with self.subTest(size=len(sprite)):
                pixels = [(x, y) for y, row in enumerate(sprite) for x, color in enumerate(row) if color != '.']
                xs, ys = zip(*pixels)
                self.assertEqual((min(xs), min(ys), max(xs), max(ys)), expected)
        self.assertEqual(len(hp.encode_pickup('genesis')), 288)
        self.assertEqual(len(hp.encode_pickup('snes')), 160)

    def test_health_art_keeps_two_lobes_and_a_point(self):
        for heart in (ht.HEART, ht.BONUS_HEART, hp.HEART_8, hp.HEART_16, hp.HEART_24):
            rows = [row.replace('0', '.') for row in heart if row.strip('.0')]
            with self.subTest(heart=heart):
                self.assertEqual(sum(bool(lobe) for lobe in rows[0].split('.')), 2)
                self.assertEqual(len(rows[-1].strip('.')), 1)

    def test_healthbar_tiles(self):
        for tile in ht.TILES:
            self.assertEqual(len(tile), 8)
            self.assertTrue(all(len(row) == 8 and set(row) <= set("0123") for row in tile))
            self.assertEqual(ht.encode_genesis(tile).hex(), "".join(tile))
            encoded = ht.encode_snes(tile)
            self.assertEqual(len(encoded), 32)
            decoded = []
            for y in range(8):
                planes = [encoded[y * 2 + offset] for offset in (0, 1, 16, 17)]
                row = []
                for x in range(8):
                    value = sum(((plane >> (7 - x)) & 1) << bit
                                for bit, plane in enumerate(planes))
                    row.append(str(value))
                decoded.append("".join(row))
            self.assertEqual(tuple(decoded), tile)
        for normal in (2, 4):
            self.assertEqual(ht.slots(0, normal), (0,) * normal + (2,))
            self.assertEqual(ht.slots(normal, normal), (1,) * normal + (2,))
            self.assertEqual(ht.slots(normal + 1, normal), (1,) * normal + (3,))
            self.assertRaises(ValueError, ht.slots, normal + 2, normal)
            strips = [ht.snes_score_strip(hp, normal) for hp in range(normal + 2)]
            self.assertEqual(len(set(strips)), normal + 2)
            for strip in strips:
                self.assertEqual(len(strip), 3)
                self.assertTrue(all(len(row) == 8 and set(row) <= set("0123")
                                    for tile in strip for row in tile))

    def test_number(self):
        for n in (0,1,127,128,129,255,256,16383,16384,3145728,2**32):
            s=b.bps_number(n)
            self.assertEqual(b.read_number(s,0),(n,len(s)))
        self.assertEqual(b.bps_number(128),b"\x00\x80")
        self.assertRaises(b.GuardError,b.read_number,b"\x00",0)
    def test_roundtrip(self):
        src=bytes(range(256))*11
        dst=src[:3]+b"TEST"+src[7:-1]+b"Z"
        p=b.bps_make(src,dst,b"synthetic")
        self.assertEqual(b.bps_apply(src,p),dst)
        self.assertRaises(b.GuardError,b.bps_apply,b"wrong",p)
        self.assertRaises(b.GuardError,b.bps_apply,src,p[:-1]+bytes([p[-1]^1]))
        self.assertRaises(b.GuardError,b.bps_make,src,dst[:-1])
    def test_all_actions(self):
        # Fixed, hand-encoded BPS stream: source-read A, literal X,
        # source-copy C/D, then overlap target-copy AXCDAXCD.
        src=b"ABCD12345678"; target=b"AXCDAXCDAXCD"
        p=b"BPS1"+bytes([0x8c,0x8c,0x80,0x80,0x81,ord("X"),0x86,0x84,0x9f,0x80])
        p+=struct.pack("<II",zlib.crc32(src),zlib.crc32(target))
        p+=struct.pack("<I",zlib.crc32(p))
        self.assertEqual(b.bps_apply(src,p),target)
    def test_guards(self):
        base=bytes(b.SIZE)
        for platform in b.BASES:
            good=fake_manifests(platform)
            b.checked_edits(base,platform,good)
            for field,val in (("status","pending"),("base_crc32","00000000"),("platform","bad"),("review","")):
                m=copy.deepcopy(good); m[0][field]=val
                with self.subTest(field=field,platform=platform):
                    self.assertRaises(b.GuardError,b.checked_edits,base,platform,m)
            for field,val in (("offset",-1),("offset",b.SIZE),("offset",0x2004),
                              ("offset",0x18e if platform in ("genesis","genesis-europe") else 0xffdc),
                              ("offset",0x04 if platform in ("genesis","genesis-europe") else 0xffe4),
                              ("expected","FFFFFF"),("replacement","000000"),("replacement","01"),("trace_id","")):
                m=copy.deepcopy(good); m[0]["edits"][0][field]=val
                with self.subTest(field=field,val=val,platform=platform):
                    self.assertRaises(b.GuardError,b.checked_edits,base,platform,m)
            self.assertRaises(b.GuardError,b.verify_identity,base,platform)
            self.assertRaises(b.GuardError,b.checked_edits,base,platform,good[:2])
    def test_development_subset(self):
        base=bytes(b.SIZE)
        for platform in b.BASES:
            mans=fake_manifests(platform)
            for state in ("H","HV","R","HR","HVR"):
                mods=b.STATES[state]
                selected=[m for m in mans if m["module"] in mods]
                checked=b.checked_edits(base,platform,selected,required=mods)
                self.assertEqual(set(checked),set(mods))
                result=b.compose(base,platform,checked,mods)
                self.assertTrue(b.header_status(result,platform)["valid"])
            self.assertRaises(b.GuardError,b.checked_edits,base,platform,mans[1:2],required=("V",))
            self.assertRaises(b.GuardError,b.checked_edits,base,platform,mans[:1],required=("H","R"))
            # Full release must still reject an incomplete module set.
            self.assertRaises(b.GuardError,b.checked_edits,base,platform,mans[:1])

    def test_hud_release_requires_both_hud_manifests(self):
        base = bytes(b.SIZE)
        identity = b.hashes(base)
        with tempfile.TemporaryDirectory() as temp, patch.dict(
            b.BASES, {"snes": {key: identity[key] for key in ("crc32", "sha1")}}
        ):
            root = pathlib.Path(temp)
            rom = root / "clean.sfc"
            rom.write_bytes(base)
            health, cape, _ = fake_manifests("snes")
            (root / "H.json").write_text(json.dumps(health))
            out = root / "release"
            with self.assertRaises(FileNotFoundError):
                b.make_hud_release(rom, "snes", root, out)
            self.assertFalse(out.exists())
            (root / "V.json").write_text(json.dumps({**cape, "status": "pending_rom_trace"}))
            with self.assertRaisesRegex(b.GuardError, "V: pending"):
                b.make_hud_release(rom, "snes", root, out)
            self.assertFalse(out.exists())
            (root / "V.json").write_text(json.dumps(cape))
            with self.assertRaises(FileNotFoundError):
                b.make_release(rom, "snes", root, out)
            report = b.make_hud_release(rom, "snes", root, out)
            self.assertEqual(report["modules"], ["H", "V"])
            self.assertEqual(set(report["states"]), {"clean", "H", "HV"})
            self.assertEqual({(p["from"], p["to"]) for p in report["patches"]},
                             {("clean", "H"), ("clean", "HV"), ("H", "HV")})
            self.assertEqual(len(list(out.glob("*.bps"))), 3)

    def test_bps_inspection(self):
        src=b"0123456789"; dst=b"012xx56789"
        patch=b.bps_make(src,dst)
        self.assertEqual(ip.inspect(patch)["potential_write_ranges"],[[3,5]])
        self.assertEqual(ip.inspect(patch)["source_crc32_claim"],f"{b.crc(src):08X}")
        corrupt=patch[:-1]+bytes([patch[-1]^1])
        self.assertRaises(b.GuardError,ip.inspect,corrupt)
        # All four BPS action types, including a relocated copy and overlap copy.
        src=b"ABCD12345678"; target=b"AXCDAXCDAXCD"
        p=b"BPS1"+bytes([0x8c,0x8c,0x80,0x80,0x81,ord("X"),0x86,0x84,0x9f,0x80])
        p+=struct.pack("<II",zlib.crc32(src),zlib.crc32(target))
        p+=struct.pack("<I",zlib.crc32(p))
        self.assertEqual(ip.inspect(p)["action_bytes"],{"SourceRead":1,"TargetRead":1,"SourceCopy":2,"TargetCopy":8})
        self.assertEqual(ip.inspect(p)["potential_write_ranges"],[[1,2],[4,12]])
    def test_ips_inspection(self):
        # Two adjacent records, one literal and one RLE. Explicit truncation.
        patch=b"PATCH"+bytes.fromhex("0000100002ABCD00001200000003EF")+b"EOF"+bytes.fromhex("000020")
        report=ip.inspect(patch)
        self.assertEqual(report["potential_write_ranges"],[[16,21]])
        self.assertEqual(report["truncate_to"],32)
        self.assertRaises(b.GuardError,ip.inspect,patch[:-1])
        self.assertRaises(b.GuardError,ip.inspect,b"PATCH"+bytes.fromhex("00001000000000EF")+b"EOF")
    def test_bps_boundary_guard(self):
        self.assertRaises(b.GuardError,b.read_number,b"\x00\x80",0,1)
        # Action continuation crosses into CRC footer. Recalculate CRC deliberately.
        src=b"A"; target=b"A"
        p=b"BPS1"+bytes([0x81,0x81,0x80,0x00])+struct.pack("<II",b.crc(src),b.crc(target))
        p+=struct.pack("<I",b.crc(p))
        self.assertRaises(b.GuardError,b.bps_apply,src,p)
        self.assertRaises(b.GuardError,ip.inspect,p)
    def test_trace_compare(self):
        with tempfile.TemporaryDirectory() as temp:
            a=pathlib.Path(temp)/"a.csv"; c=pathlib.Path(temp)/"c.csv"
            fields=("frame","input_mask","logical_hp")
            a.write_text("frame,input_mask,logical_hp\n0,0,2\n1,1,1\n")
            c.write_text(a.read_text())
            self.assertTrue(ct.compare(a,c,fields)["passes_selected_trace"])
            c.write_text("frame,input_mask,logical_hp\n0,0,2\n1,1,2\n")
            self.assertEqual(ct.compare(a,c,fields)["frames_mismatched"],1)
            c.write_text("frame,input_mask,logical_hp\n0,0,2\n1,0,1\n")
            self.assertRaises(ValueError,ct.compare,a,c,fields)
            c.write_text("frame,input_mask,logical_hp\n0,0,2\n2,1,1\n")
            self.assertRaises(ValueError,ct.compare,a,c,fields)

    def test_snes_route_rejects_different_controller_input(self):
        with tempfile.TemporaryDirectory() as temp:
            clean = pathlib.Path(temp) / "clean.csv"
            candidate = pathlib.Path(temp) / "candidate.csv"
            header = ",".join(ct.SNES_ROUTE_FIELDS) + "\n"
            clean.write_text(header + "4200,,32,328,2,1,2,0,5\n4201,B,32,328,2,1,2,0,5\n")
            candidate.write_text(clean.read_text())
            self.assertTrue(ct.compare(clean, candidate, ct.SNES_ROUTE_FIELDS,
                                       input_field="input")["passes_selected_trace"])
            candidate.write_text(header + "4200,,32,328,2,1,2,0,5\n4201,Right+B,32,328,2,1,2,0,5\n")
            with self.assertRaisesRegex(ValueError, "Input mismatch at frame 4201"):
                ct.compare(clean, candidate, ct.SNES_ROUTE_FIELDS, input_field="input")

    def test_research_tables(self):
        root=pathlib.Path(__file__).resolve().parents[1]
        with (root/"reference/stage_access.csv").open(newline="") as f:
            access=list(csv.DictReader(f))
        for platform in ("Genesis","SNES"):
            entries=[r for r in access if r["platform"]==platform]
            self.assertEqual(len(entries),25)
            self.assertEqual(len({r["stage"] for r in entries}),25)
            self.assertTrue(all(r["status"]=="DEV_ENTRY_VERIFIED" for r in entries))
        snes = {row["stage"]: row["published_password"] for row in access if row["platform"]=="SNES"}
        self.assertEqual(snes["Boogerville 4"],"ASM BM SC")
        with (root/"reference/addresses.csv").open(newline="") as f:
            for row in csv.DictReader(f):
                if row["kind"]=="Game Genie decoded CPU":
                    code=row["source"].split()[-1]
                    func=d.genesis if row["platform"]=="Genesis" else d.snes
                    a,val=func(code)
                    self.assertEqual(a,int(row["address"],16))
                    self.assertEqual(val,int(row["published_value_or_context"].split()[0],16))
    def test_checksums_and_composition(self):
        for platform in b.BASES:
            img=bytearray(b.SIZE)
            img[0x200:0x202]=b"\x12\x34"
            img[0x200000]=7
            base=bytes(img)
            expected=0x1934 if platform in ("genesis","genesis-europe") else (0x1fe+0x12+0x34+14)&0xffff
            self.assertEqual(b.checksum_value(base,platform),expected)
            fixed=b.finalize(base,platform)
            self.assertTrue(b.header_status(fixed,platform)["valid"])
            self.assertEqual(b.finalize(fixed,platform),fixed)
            edits=b.checked_edits(base,platform,fake_manifests(platform))
            states={k:b.compose(base,platform,edits,v) for k,v in b.STATES.items()}
            self.assertEqual(states["HVR"],b.compose(base,platform,edits,("R","V","H")))
            self.assertEqual(states["HR"],b.compose(base,platform,edits,("R","H")))
            for x in states:
                if x!="clean": self.assertTrue(b.header_status(states[x],platform)["valid"])
            self.assertEqual(len(set(states.values())),6)
            for frm,to,label in b.ROUTES:
                with self.subTest(platform=platform,route=label):
                    self.assertEqual(b.bps_apply(states[frm],b.bps_make(states[frm],states[to])),states[to])
    def test_duplicate_routes(self):
        self.assertEqual(len(b.ROUTES),11)
        self.assertEqual(len({r[2] for r in b.ROUTES}),11)
        self.assertEqual(b.ROUTES[0], ("clean", "HR", "Main"))
        self.assertIn(("clean", "HVR", "Main_with_Default_Health_Cape"), b.ROUTES)
        self.assertIn(("clean", "H", "Healthbar_Only"), b.ROUTES)
        self.assertIn(("clean", "HV", "Healthbar_with_Default_Health_Cape"), b.ROUTES)
    def test_cheats(self):
        self.assertEqual(d.genesis("AA5T-AAEA"),(0x003780,0))
        self.assertEqual(d.genesis("RY5T-A6XY"),(0x003774,0x4e75))
        self.assertEqual(d.snes("8BF0-5FAD"),(0xc01147,0xb9))
        self.assertEqual(d.snes("DD53-E760"),(0xc173ee,0))
        self.assertRaises(ValueError,d.snes,"WRONG")
        self.assertRaises(ValueError,d.genesis,"WRONG")

if __name__=="__main__": unittest.main()
