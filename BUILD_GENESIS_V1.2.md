# Boogerman: Redone v1.2 Genesis source

By RetchERezzed

This archive contains the v1.2 Genesis source and build tools. Use Python 3.10 or later, GNU binutils for m68k, and your own verified headerless USA and Europe cartridge images.

Run these commands from the archive root in a POSIX shell. Supply a clean ROM directory containing `genesis_usa.md` and `genesis_europe.md`.

```sh
mkdir -p build
python3 Boogerman_v1_Project/tools/healthbar_tiles.py genesis build/genesis_hp_meter.4bpp --large-heart-meter
python3 Boogerman_v1_Project/tools/heart_pickup_tiles.py genesis build/genesis_heart_pickup.4bpp

build_genesis() {
    region=$1
    variant=$2
    upload=$3
    after=$4
    shift 4
    m68k-linux-gnu-as -m68000 -I build \
        --defsym EnableCapeOption=1 --defsym EnableCapacityProbe=1 \
        --defsym EnableLabeledMeter=1 --defsym EnableMeterTailProbe=1 \
        --defsym EnableShortMeterTailProbe=1 --defsym EnableMeterSatDmaProbe=1 \
        --defsym EnableMeterBootProbe=1 --defsym EnableGroupedSatProbe=1 \
        --defsym EnableHeartPickup=1 --defsym EnableOwnedHeartHud=1 \
        --defsym "MeterNativeSatUpload=$upload" --defsym "MeterNativeAfterSat=$after" \
        "$@" -o "build/$region.o" Boogerman_v1_Project/src/genesis_healthbar.s
    m68k-linux-gnu-ld --entry=DrawHealthbar -Ttext=0x2f1000 --oformat=binary \
        -o "build/$region-$variant.code" "build/$region.o"
}

build_genesis usa heart-v1.2 0x4e78 0x4ece
build_genesis europe heart-split-v1.2 0x4e80 0x4ed6 --defsym EnableSplitBootArt=1
python3 build_redone_genesis_v11.py /path/to/clean-roms build QA.md new-release --version 1.2
```

The builder checks the original cartridge identity, assembles and checks the exact edited ranges, and compares both editions with the tested output hashes before emitting the BPS package. The source checkout derives the shared tile data from the matched cartridge.
