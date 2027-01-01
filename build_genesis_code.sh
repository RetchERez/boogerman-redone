#!/bin/sh
set -eu

case "${1:-legacy}" in
    legacy) region=legacy ;;
    usa) region=usa; upload=0x4e78; after=0x4ece ;;
    europe) region=europe; upload=0x4e80; after=0x4ed6 ;;
    *) echo 'Usage: build_genesis_code.sh [legacy|usa|europe]' >&2; exit 2 ;;
esac
variant=${2:-grouped}
case "$variant" in
    grouped) set -- ;;
    native-cape) set -- --defsym EnableNativeCapeIconProbe=1 ;;
    heart) set -- --defsym EnableHeartPickup=1 ;;
    heart-split) set -- --defsym EnableHeartPickup=1 --defsym EnableSplitBootArt=1 ;;
    heart-v1.1|heart-v1.2) set -- --defsym EnableHeartPickup=1 --defsym EnableOwnedHeartHud=1 ;;
    heart-split-v1.1|heart-split-v1.2) set -- --defsym EnableHeartPickup=1 --defsym EnableSplitBootArt=1 --defsym EnableOwnedHeartHud=1 ;;
    *) echo 'Unknown Genesis renderer' >&2; exit 2 ;;
esac

cd work/private/m68k-tools
archive=binutils-m68k-linux-gnu_2.46-3ubuntu2_amd64.deb
for lib in libopcodes-2.46-m68k.so libbfd-2.46-m68k.so libctf-m68k.so.0.0.0; do
    dpkg-deb --fsys-tarfile "$archive" | tar -xO "./usr/lib/x86_64-linux-gnu/$lib" > "$lib"
done
cp libctf-m68k.so.0.0.0 libctf-m68k.so.0
export LD_LIBRARY_PATH="$(pwd)"
project=../../Boogerman_v1_Project
if [ "$region" = legacy ]; then
    ./assemble -m68000 -o code.o "$project/src/genesis_healthbar.s"
    ./link --entry=DrawHealthbar -Ttext=0x2f1000 --oformat=binary -o healthbar.code code.o
    wc -c healthbar.code
else
    scratch=$(mktemp -d)
    trap 'rm -f "$scratch/genesis_hp_meter.4bpp" "$scratch/genesis_heart_pickup.4bpp" "$scratch/healthbar.o"; rmdir "$scratch"' EXIT
    art=--labeled-meter
    if [ "$variant" = native-cape ]; then art=--native-cape-count; fi
    case "$variant" in
    heart*)
        art=--heart-meter
        case "$variant" in *v1.2) art=--large-heart-meter ;; esac
        python3 "$project/tools/heart_pickup_tiles.py" genesis "$scratch/genesis_heart_pickup.4bpp"
        ;;
    esac
    python3 "$project/tools/healthbar_tiles.py" genesis "$scratch/genesis_hp_meter.4bpp" "$art"
    ./assemble -m68000 --defsym EnableCapeOption=1 --defsym EnableCapacityProbe=1 \
        --defsym EnableLabeledMeter=1 --defsym EnableMeterTailProbe=1 \
        --defsym EnableShortMeterTailProbe=1 --defsym EnableMeterSatDmaProbe=1 \
        --defsym EnableMeterBootProbe=1 --defsym EnableGroupedSatProbe=1 \
        --defsym "MeterNativeSatUpload=$upload" --defsym "MeterNativeAfterSat=$after" \
        "$@" \
        -I "$scratch" -o "$scratch/healthbar.o" "$project/src/genesis_healthbar.s"
    ./link --entry=DrawHealthbar -Ttext=0x2f1000 --oformat=binary -o "$region-$variant.code" "$scratch/healthbar.o"
    wc -c "$region-$variant.code"
fi
