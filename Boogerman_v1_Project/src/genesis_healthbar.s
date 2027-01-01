/* Boogerman: Redone, Healthbar Only for the USA and Europe Genesis revisions.
 * By RetchERezzed
 * References the resident native HUD tiles. Ships no original graphics data.
 */

    .text
    .globl DrawHealthbar
    .globl FixedCape

    .equ native_object_render, 0x004882
    .equ native_after_objects, 0x0015c4
    .equ native_palette_lane, 0x000cd0
    .equ rendered_color_one, 0x00ff23a4
    .equ rendered_color_two, 0x00ff23a6
    .equ gameplay_level, 0x00ff0254
    .equ show_status, 0x00ff0246
    .equ scene_status, 0x00ff0a65
    .equ fade_status, 0x00ff0284
    .equ player_health, 0x00ff1a3e
    .equ recovery, 0x00ff0248
    .ifdef EnableOwnedHeartHud
    .equ normal_meter_pattern, 0x85fd
    .else
    .equ normal_meter_pattern, 0x85e0
    .endif
    .set defined_capacity_spacing, 0
    .ifdef EnableCapacityProbe
    .ifndef EnableLabeledMeter
    .set defined_capacity_spacing, 1
    .endif
    .endif
    .set use_grouped_sat_upload, 0
    .ifdef EnableGroupedSatProbe
    .ifndef EnableNativeCapeIconProbe
    .set use_grouped_sat_upload, 1
    .endif
    .endif

DrawHealthbar:
    jsr native_object_render
    move.w %sr, -(%sp)
    .ifdef EnableNativeCapeIconProbe
    cmpi.w #2, %d2
    blt.w .native_icon_done
    cmpi.w #6, gameplay_level
    blo.s .native_icon_hide
    btst #0, scene_status
    beq.s .native_icon_hide
    tst.w show_status
    beq.s .native_icon_hide
    btst #4, fade_status+1
    bne.s .native_icon_hide
    move.l %d0, -(%sp)
    move.w player_health, %d0
    subq.w #1, %d0
    cmpi.b #1, 0x2f11fe
    beq.s .native_icon_extended
    cmpi.w #2, %d0
    bhi.s .native_icon_restore
    bne.s .native_icon_draw
    moveq #5, %d0
    bra.s .native_icon_draw
.native_icon_extended:
    cmpi.w #4, %d0
    bhi.s .native_icon_restore
.native_icon_draw:
    addi.w #0x85e0, %d0
    move.w #0x0089, 0x145e(%a1)
    move.b #0x0a, 0x1460(%a1)
    move.l #0x8794810c, 0x1462(%a1)
    move.w #0x0090, 0x1466(%a1)
    clr.b 0x1468(%a1)
    move.w %d0, 0x146a(%a1)
    move.w #0x0128, 0x146c(%a1)
    move.l (%sp)+, %d0
    bra.s .native_icon_done
.native_icon_restore:
    move.l (%sp)+, %d0
.native_icon_hide:
    bclr #7, 0x1464(%a1)
.native_icon_done:
    move.w (%sp)+, %ccr
    jmp native_after_objects
    .else
    .ifdef EnableGroupedSatProbe
DrawGroupedMeter:
    /* Both the two- and three-sprite rows use the last native spare slots. */
    cmpi.w #2, %d2
    blt.w .group_done
    cmpi.w #6, gameplay_level
    blo.w .hide_group
    btst #0, scene_status
    beq.w .hide_group
    tst.w show_status
    beq.w .hide_group
    btst #4, fade_status+1
    bne.w .hide_group
    movem.l %d0/%a0-%a1, -(%sp)
    move.w player_health, %d0
    subq.w #1, %d0
    cmpi.b #1, 0x2f11fe
    bne.s .group_normal
    cmpi.w #4, %d0
    bhi.s .hide_group_restored
    cmpi.w #3, %d2
    blt.s .hide_group_restored
    add.w %d0, %d0
    add.w %d0, %d0
    add.w %d0, %d0
    lea GroupedExtended(%pc), %a0
    move.w #0x0090, 0x1456(%a1)
    move.b #4, 0x1458(%a1)
    move.l #0x85e00108, 0x145a(%a1)
    lea 0x145e(%a1), %a1
    bra.s .group_draw_pair
.group_normal:
    cmpi.w #2, %d0
    bhi.s .hide_group_restored
    .ifdef EnableOwnedHeartHud
    bra.w DrawOwnedHeartPair
    .endif
    add.w %d0, %d0
    add.w %d0, %d0
    add.w %d0, %d0
    lea GroupedNormal(%pc), %a0
    lea 0x145e(%a1), %a1
.group_draw_pair:
    move.w #0x0090, (%a1)
    move.b #4, 2(%a1)
    move.l (%a0,%d0.w), 4(%a1)
    move.w #0x0090, 8(%a1)
    move.b #4, 10(%a1)
    move.l 4(%a0,%d0.w), 12(%a1)
    movem.l (%sp)+, %d0/%a0-%a1
    bra.s .group_done
.hide_group_restored:
    movem.l (%sp)+, %d0/%a0-%a1
.hide_group:
    cmpi.w #normal_meter_pattern, 0x1462(%a1)
    bne.s .hide_extended_group
    clr.w 0x1462(%a1)
.hide_extended_group:
    cmpi.w #3, %d2
    blt.s .group_done
    cmpi.w #0x85e0, 0x145a(%a1)
    bne.s .group_done
    clr.w 0x145a(%a1)
.group_done:
    move.w (%sp)+, %ccr
    jmp native_after_objects
    .else
    .ifdef EnableLabeledMeter
    cmpi.w #4, %d2
    .else
    cmpi.w #3, %d2
    .endif
    blt.s .guard_reject
    cmpi.w #6, gameplay_level
    blo.s .guard_reject
    btst #0, scene_status
    beq.s .guard_reject
    tst.w show_status
    beq.s .guard_reject
    btst #4, fade_status+1
    bne.s .guard_reject
    .ifdef EnableCapacityProbe
    bra.s .guard_accept
.guard_reject:
    .ifdef EnableShortMeterTailProbe
    bra.w .hide_meter
    .else
    bra.w .native_tail
    .endif
.guard_accept:
    .else
    .set .guard_reject, .native_tail
    .endif

    movem.l %d0-%d2/%a0-%a1, -(%sp)
    /* Native render leaves D2 unused entries and A1 just past the table. */
    .ifndef EnableMeterTailProbe
    move.w %d2, %d0
    lsl.w #3, %d0
    suba.w %d0, %a1
    .endif
    move.w player_health, %d0
    subq.w #1, %d0
    .ifdef EnableCapacityProbe
    cmpi.b #1, 0x2f11fe
    bne.s .two_normal
    cmpi.w #4, %d0
    .ifdef EnableShortMeterTailProbe
    bhi.s .hide_and_restore
    .else
    bhi.s .restore
    .endif
    .ifdef EnableLabeledMeter
    cmpi.w #6, %d2
    .ifdef EnableShortMeterTailProbe
    blt.s .hide_and_restore
    .else
    blt.s .restore
    .endif
    mulu.w #12, %d0
    lea LabeledExtended(%pc), %a0
    adda.w %d0, %a0
    move.w #0x0108, %d1
    moveq #5, %d2
    .ifdef EnableMeterTailProbe
    lea -48(%a1), %a1
    .endif
    .else
    cmpi.w #5, %d2
    blt.s .restore
    mulu.w #10, %d0
    lea ExtendedPips(%pc), %a0
    adda.w %d0, %a0
    move.w #0x010a, %d1
    moveq #4, %d2
    .endif
    bra.s .pip
.two_normal:
    .endif
    cmpi.w #2, %d0
    .ifdef EnableShortMeterTailProbe
    bhi.s .hide_and_restore
    .else
    bhi.s .restore
    .endif
    .ifdef EnableLabeledMeter
    mulu.w #8, %d0
    lea LabeledNormal(%pc), %a0
    adda.w %d0, %a0
    move.w #0x0110, %d1
    moveq #3, %d2
    .ifdef EnableMeterTailProbe
    lea -32(%a1), %a1
    .endif
    .else
    mulu.w #6, %d0
    lea Pips(%pc), %a0
    adda.w %d0, %a0
    move.w #0x0114, %d1
    moveq #2, %d2
    .endif
.pip:
    .ifdef EnableLabeledMeter
    move.w #0x0090, 0x146e(%a1)
    .else
    move.w #0x0084, 0x146e(%a1)
    .endif
    clr.b 0x1470(%a1)
    move.w (%a0)+, 0x1472(%a1)
    move.w %d1, 0x1474(%a1)
    .if defined_capacity_spacing
    cmpi.w #1, %d2
    bne.s .next_pip
    cmpi.b #1, 0x2f11fe
    bne.s .next_pip
    addq.w #4, %d1
.next_pip:
    .endif
    addq.w #8, %d1
    addq.w #8, %a1
    dbra %d2, .pip
.restore:
    movem.l (%sp)+, %d0-%d2/%a0-%a1
.native_tail:
    move.w (%sp)+, %ccr
    jmp native_after_objects
    .ifdef EnableShortMeterTailProbe
.hide_and_restore:
    movem.l (%sp)+, %d0-%d2/%a0-%a1
.hide_meter:
    cmpi.w #4, %d2
    blt.s .native_tail
    cmpi.w #0x85e0, 0x1452(%a1)
    bne.s .clear_extended_flag
    clr.w 0x1452(%a1)
.clear_extended_flag:
    cmpi.w #6, %d2
    blt.s .native_tail
    cmpi.w #0x85e0, 0x1442(%a1)
    bne.s .native_tail
    clr.w 0x1442(%a1)
    bra.s .native_tail
    .endif
    .endif

    .endif

    .ifndef EnableLabeledMeter
Pips:
    .word 0x86d5, 0x86d6, 0x86d6
    .word 0x86d5, 0x86d5, 0x86d6
    .word 0x86d5, 0x86d5, 0x86f1
    .endif

    .org 0x100
FixedCape:
    jsr native_palette_lane
    cmpa.l #0x00ff0000, %a2
    bne.s .native_palette_tail
    tst.w recovery
    bne.s .native_palette_tail
    .ifdef EnableCapacityProbe
    cmpi.b #1, 0x2f11fe
    bne.s .ordinary_bonus
    cmpi.w #5, player_health
    bne.s .native_palette_tail
    bra.s .check_cape_option
.ordinary_bonus:
    .endif
    cmpi.w #3, player_health
    bne.s .native_palette_tail
    .ifdef EnableCapacityProbe
.check_cape_option:
    .endif
    .ifdef EnableCapeOption
    tst.b 0x2f11ff
    bne.s .native_palette_tail
    .endif
    /* Keep the bonus palette clock and original cycle, with fixed cape output. */
    move.w #0x000e, rendered_color_one
    move.w #0x000a, rendered_color_two
.native_palette_tail:
    subq.w #1, 0x05f4(%a2)
    rts

    .if defined_capacity_spacing
ExtendedPips:
    .word 0x86d5, 0x86d6, 0x86d6, 0x86d6, 0x86d6
    .word 0x86d5, 0x86d5, 0x86d6, 0x86d6, 0x86d6
    .word 0x86d5, 0x86d5, 0x86d5, 0x86d6, 0x86d6
    .word 0x86d5, 0x86d5, 0x86d5, 0x86d5, 0x86d6
    .word 0x86d5, 0x86d5, 0x86d5, 0x86d5, 0x86f1
    .endif

    .ifdef EnableLabeledMeter
    .ifndef EnableGroupedSatProbe
LabeledNormal:
    .word 0x85e0, 0x85e2, 0x85e1, 0x85e3
    .word 0x85e0, 0x85e2, 0x85e2, 0x85e3
    .word 0x85e0, 0x85e2, 0x85e2, 0x85e4
LabeledExtended:
    .word 0x85e0, 0x85e2, 0x85e1, 0x85e1, 0x85e1, 0x85e3
    .word 0x85e0, 0x85e2, 0x85e2, 0x85e1, 0x85e1, 0x85e3
    .word 0x85e0, 0x85e2, 0x85e2, 0x85e2, 0x85e1, 0x85e3
    .word 0x85e0, 0x85e2, 0x85e2, 0x85e2, 0x85e2, 0x85e3
    .word 0x85e0, 0x85e2, 0x85e2, 0x85e2, 0x85e2, 0x85e4
    .endif

    .org 0x200
LoadLabeledMeter:
    .ifdef EnableMeterBootProbe
    .ifdef EnableSplitBootArt
    /* Write art in place of the native blank VRAM span $BC00-$BE5F.
       The 19 tiles replace 152 clear longwords and advance the same VDP
       auto-increment stream, leaving the native clear's final pointer. */
    .if !use_grouped_sat_upload
    .error "Split boot art requires the grouped meter"
    .endif
    .ifndef EnableHeartPickup
    .error "Split boot art requires the heart pickup"
    .endif
    move.w #0x2eff, %d1
.clear_before_art:
    move.l %d0, (%a0)
    dbra %d1, .clear_before_art
    movem.l %d0-%d1/%a1-%a2, -(%sp)
    lea GroupedPatternOrder(%pc), %a2
    moveq #9, %d1
.next_meter_tile:
    moveq #0, %d0
    move.b (%a2)+, %d0
    lea LabelPatterns(%pc), %a1
    adda.w %d0, %a1
    .rept 8
    move.l (%a1)+, (%a0)
    .endr
    dbra %d1, .next_meter_tile
    bsr.w LoadHeartPickup
    movem.l (%sp)+, %d0-%d1/%a1-%a2
    .ifdef EnableOwnedHeartHud
    bra.w FinishOwnedHeartClear
    .endif
    move.w #0x1067, %d1
.clear_after_art:
    move.l %d0, (%a0)
    dbra %d1, .clear_after_art
    rts
    .else
    /* Replay the display initialization's native clear, then populate the
       experimentally reserved patterns once per display initialization. */
.clear_video:
    move.l %d0, (%a0)
    dbra %d1, .clear_video
    move.l %a1, -(%sp)
    move.l #0x7c000002, 4(%a0)
    .if use_grouped_sat_upload
    movem.l %d0/%a2, -(%sp)
    lea GroupedPatternOrder(%pc), %a2
    moveq #9, %d1
.boot_group_pattern:
    moveq #0, %d0
    move.b (%a2)+, %d0
    lea LabelPatterns(%pc), %a1
    adda.w %d0, %a1
    moveq #15, %d0
.boot_group_words:
    move.w (%a1)+, (%a0)
    dbra %d0, .boot_group_words
    dbra %d1, .boot_group_pattern
    movem.l (%sp)+, %d0/%a2
    .else
    lea LabelPatterns(%pc), %a1
    move.w #(LabelPatternsEnd-LabelPatterns)/2-1, %d1
.boot_copy_patterns:
    move.w (%a1)+, (%a0)
    dbra %d1, .boot_copy_patterns
    .endif
    .ifdef EnableHeartPickup
    bsr.w LoadHeartPickup
    .endif
    .ifdef EnableOwnedHeartHud
    move.l #0x7fa00002, 4(%a0)
    bsr.w CopyOwnedHeartPatterns
    .endif
    move.l #0x40000000, 4(%a0)
    move.l (%sp)+, %a1
    rts
    .endif
    .else
    /* Replay the exact common HUD decompressor call at the guarded hook. */
    move.w #0x00bc, %d0
    move.w #0xd000, %d1
    jsr 0x001496
    move.w %sr, -(%sp)
    ori.w #0x0700, %sr
    movem.l %d0/%a0-%a1, -(%sp)
    lea 0xc00000, %a1
    move.w #0x8f02, 4(%a1)
    move.l #0x7c000002, 4(%a1)
    lea LabelPatterns(%pc), %a0
    move.w #(LabelPatternsEnd-LabelPatterns)/2-1, %d0
.copy_patterns:
    move.w (%a0)+, (%a1)
    dbra %d0, .copy_patterns
    movem.l (%sp)+, %d0/%a0-%a1
    move.w (%sp)+, %sr
    rts
    .endif

LabelPatterns:
    .incbin "genesis_hp_meter.4bpp"
LabelPatternsEnd:
    .endif

    .ifdef EnableMeterTailProbe
    .org 0x300
    .ifdef EnableMeterSatDmaProbe
UploadSecondSat:
    /* Keep the first upload's HUD sprites unless the native second build
       used one of their slots. The following VBlank routine is still native. */
    cmpi.b #1, 0x2f11fe
    bne.s .four_slots
    .ifdef EnableNativeCapeIconProbe
    btst #7, 0xff16e4
    beq.s .full_upload
    cmpi.w #0x0180, 0xff16de
    bne.s .full_upload
    move.w #0x9338, 0xff3834
    .elseif use_grouped_sat_upload
    cmpi.w #0x85e0, 0xff16da
    bne.s .full_upload
    cmpi.w #0x0180, 0xff16de
    bne.s .full_upload
    move.w #0x9334, 0xff3834
    .else
    cmpi.w #0x85e0, 0xff16c2
    bne.s .full_upload
    cmpi.w #0x0180, 0xff16be
    bne.s .full_upload
    move.w #0x9328, 0xff3834
    .endif
    bra.s .short_upload
.four_slots:
    .ifdef EnableNativeCapeIconProbe
    btst #7, 0xff16e4
    beq.s .full_upload
    cmpi.w #0x0180, 0xff16d6
    bne.s .full_upload
    move.w #0x9338, 0xff3834
    .elseif use_grouped_sat_upload
    cmpi.w #normal_meter_pattern, 0xff16e2
    bne.s .full_upload
    cmpi.w #0x0180, 0xff16de
    bne.s .full_upload
    move.w #0x9338, 0xff3834
    .else
    cmpi.w #0x85e0, 0xff16d2
    bne.s .full_upload
    cmpi.w #0x0180, 0xff16ce
    bne.s .full_upload
    move.w #0x9330, 0xff3834
    .endif
.short_upload:
    jsr MeterNativeSatUpload
    move.w #0x9340, 0xff3834
    jmp MeterNativeAfterSat
.full_upload:
    jsr MeterNativeSatUpload
    jmp MeterNativeAfterSat
    .else
RestoreMeterPositions:
    /* The native offscreen fill clears Y only. The first pass owns the
       attributes of the reserved last four or six spare entries. */
    jsr native_object_render
    move.w %sr, -(%sp)
    cmpi.w #4, %d2
    blt.w .done
    .ifndef EnableShortMeterTailProbe
    btst #0, scene_status
    beq.s .done
    tst.w show_status
    beq.s .done
    btst #4, fade_status+1
    bne.s .done
    tst.w player_health
    beq.s .done
    cmpi.w #6, gameplay_level
    blo.s .done
    .endif
    cmpi.b #1, 0x2f11fe
    bne.s .draw_four
    cmpi.w #6, %d2
    blt.s .done
    .ifndef EnableShortMeterTailProbe
    cmpi.w #5, player_health
    bhi.s .done
    .endif
    cmpi.w #0x85e0, 0x1442(%a1)
    bne.s .done
    move.w #0x0090, 0x143e(%a1)
    move.w #0x0090, 0x1446(%a1)
    bra.s .draw_tail
.draw_four:
    .ifndef EnableShortMeterTailProbe
    cmpi.w #3, player_health
    bhi.s .done
    .endif
    cmpi.w #0x85e0, 0x1452(%a1)
    bne.s .done
.draw_tail:
    move.w #0x0090, 0x144e(%a1)
    move.w #0x0090, 0x1456(%a1)
    move.w #0x0090, 0x145e(%a1)
    move.w #0x0090, 0x1466(%a1)
.done:
    move.w (%sp)+, %ccr
    jmp native_after_objects
    .endif
    .endif

    .ifdef EnableGroupedSatProbe
    .org 0x380
GroupedPatternOrder:
    .byte 0, 64, 64, 32, 32, 96, 64, 96, 64, 128
GroupedNormal:
    .word 0x85e0, 0x0110, 0x85e4, 0x0120
    .word 0x85e0, 0x0110, 0x85e6, 0x0120
    .word 0x85e0, 0x0110, 0x85e8, 0x0120
GroupedExtended:
    .word 0x85e3, 0x0118, 0x85e4, 0x0128
    .word 0x85e2, 0x0118, 0x85e4, 0x0128
    .word 0x85e1, 0x0118, 0x85e4, 0x0128
    .word 0x85e1, 0x0118, 0x85e6, 0x0128
    .word 0x85e1, 0x0118, 0x85e8, 0x0128
    .endif

    .ifdef EnableHeartPickup
    .org 0x400
LoadHeartPickup:
    /* The cape actor alone references these original tiles at $BD40. */
    .ifdef EnableSplitBootArt
    lea HeartPickupPatterns(%pc), %a1
    move.w #(HeartPickupPatternsEnd-HeartPickupPatterns)/16-1, %d1
.copy_heart:
    .rept 4
    move.l (%a1)+, (%a0)
    .endr
    dbra %d1, .copy_heart
    .else
    move.l #0x7d400002, 4(%a0)
    lea HeartPickupPatterns(%pc), %a1
    move.w #(HeartPickupPatternsEnd-HeartPickupPatterns)/4-1, %d1
.copy_heart:
    move.l (%a1)+, (%a0)
    dbra %d1, .copy_heart
    .endif
    rts
HeartPickupPatterns:
    .incbin "genesis_heart_pickup.4bpp"
HeartPickupPatternsEnd:
    .endif

    .ifdef EnableOwnedHeartHud
    .org 0x540
DrawOwnedHeartPair:
    /* Tiles $5FD and $5FE are outside the native scene graphics upload.
       Keep the original one-, two-, and three-heart screen positions. */
    lea 0x145e(%a1), %a1
    move.w #0x0090, (%a1)
    clr.b 2(%a1)
    move.l #0x85fd0118, 4(%a1)
    move.l #0x85fd0120, 12(%a1)
    clr.b 10(%a1)
    subq.w #1, %d0
    bmi.s .first_heart_only
    move.w #0x0090, 8(%a1)
    tst.w %d0
    beq.s .restore
    move.b #4, 10(%a1)
    bra.s .restore
.first_heart_only:
    move.w #0x0180, 8(%a1)
.restore:
    movem.l (%sp)+, %d0/%a0-%a1
    bra.w .group_done

    .ifdef EnableSplitBootArt
FinishOwnedHeartClear:
    /* Continue the blanked display's native VRAM stream from $BE60. */
    move.w #0x004f, %d1
.clear_gap:
    move.l %d0, (%a0)
    dbra %d1, .clear_gap
    move.l %a1, -(%sp)
    bsr.s CopyOwnedHeartPatterns
    movea.l (%sp)+, %a1
    move.w #0x1007, %d1
.clear_rest:
    move.l %d0, (%a0)
    dbra %d1, .clear_rest
    rts
    .endif
CopyOwnedHeartPatterns:
    lea LabelPatterns+64(%pc), %a1
    .rept 8
    move.l (%a1)+, (%a0)
    .endr
    lea LabelPatterns+128(%pc), %a1
    .rept 8
    move.l (%a1)+, (%a0)
    .endr
    rts
    .endif
