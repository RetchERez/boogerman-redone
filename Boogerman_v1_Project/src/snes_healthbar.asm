; Boogerman: Redone, Healthbar Only for the exact USA HiROM image.
; By RetchERezzed
; Original presentation routines. Build through the exact-base Python guard.
hirom

!Status = $0230
!PreviousStatus = $0232
!CriticalColor = $023A
!Recovery = $0238
!PlayerHealth = $0EF8
!PlayfieldMode = $12FE
!HealthbarMap = $7E4A2C
!FirstGlyph = $0075
!GlyphAddress = $63A8
!CapacityDescriptor = $C093FC
!HeartMeterArtSize = $0050

assert read3($C04ECF) == $357F20, "Unexpected native HUD asset call"
assert read3($C08171) == $831820, "Unexpected native HUD upload call"
assert read3($C08183) == $831820, "Unexpected native paused HUD upload call"
assert read3($C003F9) == $042A20, "Unexpected native palette cycle call"
assert read4($C000B0) == $D0023AAD, "Unexpected native settled cape branch"
assert read3($C000B4) == $23800D, "Unexpected native settled cape branch"
assert read4($C08DD4) == $30C26020, "Unexpected end of native bank code"

org $C04ECF
    jsr LoadHealthbarGraphics

if defined("EnableQueuedHeartTrial")
    assert read4($C0519E) == $6002028D, "Unexpected native HUD visibility commit"
    assert read3($C08165) == $81B64C, "Unexpected native phase 2 queue tail"
    assert read4($C081B6) == $D002BEAC, "Unexpected native VRAM queue consumer"
    org $C08165
        jmp FinishQueuedHealthbar
    org $C0519E
        jmp PrepareQueuedHealthbar
    org $C08183
        jsr PrepareHealthbar
elseif defined("EnableScoreShadowHeartTrial")
    assert read4($C0519E) == $6002028D, "Unexpected native HUD visibility commit"
    assert read3($C05558) == $558420, "Unexpected native options redraw call"
    org $C0519E
        jmp PrepareHealthbar
    org $C05558
        jsr PrepareOptionsHealthbar
else
    org $C08171
        jsr PrepareHealthbar
    org $C08183
        jsr PrepareHealthbar
endif

org $C000B0
    jmp SettleCapePalette
    nop #4

org $C003F9
    jsr KeepBonusCapeRed

if defined("EnableHeartPickup")
    assert read3($C04EB9) == $514B20, "Unexpected common stage graphics tail"
    assert read4($C18A09) == $604E204E, "Unexpected first cape pickup frames"
    assert read4($C18A0D) == $604C204C, "Unexpected last cape pickup frames"
    org $C04EB9
        jsr LoadHeartPickup
    org $C18A09
        dw $21E4,$61E4,$214E,$614E
endif

if defined("EnableNativeCapeIconProbe")
    assert read3($C08191) == $21029C, "Unexpected gameplay OAM address reset"
    org $C08191
        jsr DrawNativeCapeOam
endif

if defined("EnableWarmStatusProbe")
    assert read3($C1458E) == $0000A9, "Unexpected new-game score reset load"
    assert read3($C14591) == $021E8D, "Unexpected new-game score reset store"
    org $C1458E
        jsl RestoreWarmStatus
        nop #2
endif

org $C09000
LoadHealthbarGraphics:
    jsr $357F
    ; The native loader leaves VMAIN in increment-on-high mode.
    php
    pha
    phx
    lda #!GlyphAddress
    sta $2116
if defined("EnableStageArtDma")
    ldx #HealthbarTiles
    lda #!HeartMeterArtSize
    jsr SendStageArt
else
    ldx #$0000
.tileWords:
    lda.l HealthbarTiles,x
    sta $2118
    inx #2
    cpx.w #HealthbarTilesEnd-HealthbarTiles
    bcc .tileWords
endif
    lda #!GlyphAddress
    sta $2116
if defined("EnableQueuedHeartTrial")
    lda !PlayfieldMode
    lsr
    bcc .loaded
    lda #$0000
    sta.l !HealthbarMap
.loaded:
endif
    plx
    pla
    plp
    rts

if defined("EnableScoreShadowHeartTrial")
PrepareOptionsHealthbar:
    jsr RefreshScoreShadow
    jmp $5584

PrepareHealthbar:
    ; Native score preparation owns this call site. The NMI keeps its original
    ; transfer and sends the bottom meter cells with the score.
    sta $0202
RefreshScoreShadow:
    php
    pha
    lda !PlayfieldMode
    lsr
    bcc .shadowExit
    lda !Status
    dec
    bne .shadowClear
    lda !PlayerHealth
    cmp #$0006
    bcs .shadowClear
    asl #2
    bra .shadowKey
.shadowClear:
    lda #$0000
.shadowKey:
    xba
    ora #!FirstGlyph
    cmp.l !HealthbarMap
    bne .shadowChange
.shadowExit:
    pla
    plp
    rts
.shadowChange:
    sta.l !HealthbarMap
    phx
    ldx #$0000
    and #$1C00
    beq .shadowWrite
    lda.l !CapacityDescriptor
    bne .shadowExtended
    lda !PlayerHealth
    cmp #$0004
    bcs .shadowWrite
    lda #$0000
    bra .shadowIndex
.shadowExtended:
    lda #$0009
.shadowIndex:
    clc
    adc !PlayerHealth
    adc !PlayerHealth
    adc !PlayerHealth
    asl #2
    tax
.shadowWrite:
    lda.l LabeledStrips+2,x
    sta.l !HealthbarMap+2
    lda.l LabeledStrips+4,x
    sta.l !HealthbarMap+4
    lda.l LabeledStrips+6,x
    sta.l !HealthbarMap+6
    lda.l LabeledStrips+8,x
    sta.l !HealthbarMap+8
    lda.l LabeledStrips+10,x
    sta.l !HealthbarMap+10
    plx
    bra .shadowExit
else
PrepareHealthbar:
if defined("EnableNativeCapeIconProbe")
    php
    pha
    phx
    lda !PlayfieldMode
    and #$0001
    beq .compactDone
    ldx #$0000
    lda !Status
    cmp #$0001
    bne .compactWrite
    lda !PlayerHealth
    beq .compactWrite
    cmp #$0006
    bcs .compactWrite
    lda.l !CapacityDescriptor
    cmp #$0001
    beq .compactNormal
    lda !PlayerHealth
    cmp #$0003
    bcc .compactNormal
    bne .compactWrite
    ldx #$3C7A
    bra .compactWrite
.compactNormal:
    lda !PlayerHealth
    clc
    adc #$3C74
    tax
.compactWrite:
    sep #$20
    lda #$80
    sta $2115
    rep #$20
    lda $1309
    clc
    adc #$0031
    sta $2116
    stx $2118
.compactDone:
    plx
    pla
    plp
    jmp $8318
elseif defined("EnableLabeledMeter")
    php
    pha
    phx
    lda !PlayfieldMode
    and #$0001
if defined("EnableQueuedHeartTrial")
    bne .topActive
    brl .topDone
.topActive:
else
    beq .topDone
endif
    ldx #$0000
    lda !Status
    cmp #$0001
    bne .topWrite
    lda !PlayerHealth
    beq .topWrite
if defined("EnableCapacityProbe")
    lda.l !CapacityDescriptor
    cmp #$0001
    beq .topExtended
endif
    lda !PlayerHealth
    cmp #$0004
    bcs .topWrite
    lda #$0000
    bra .topIndex
if defined("EnableCapacityProbe")
.topExtended:
    lda !PlayerHealth
    cmp #$0006
    bcs .topWrite
    lda #$0009
endif
.topIndex:
    clc
    adc !PlayerHealth
    adc !PlayerHealth
    adc !PlayerHealth
    asl #2
    tax
.topWrite:
if defined("EnableQueuedHeartTrial")
    ; The paused menu bypasses the normal VRAM queue. Refresh directly while
    ; paused and invalidate the gameplay entry when the menu relinquishes it.
    lda #$0000
    sta.l !HealthbarMap
endif
    ; BG3 row 1, columns 13 through 18 are clear in the clean HUD map.
    ; The original score transfer immediately restores its own VRAM address.
    sep #$20
    lda #$80
    sta $2115
    rep #$20
    lda $1309
    clc
    adc #$002D
    sta $2116
    lda.l LabeledStrips,x
    sta $2118
    lda.l LabeledStrips+2,x
    sta $2118
    lda.l LabeledStrips+4,x
    sta $2118
    lda.l LabeledStrips+6,x
    sta $2118
    lda.l LabeledStrips+8,x
    sta $2118
    lda.l LabeledStrips+10,x
    sta $2118
.topDone:
    plx
    pla
    plp
    jmp $8318
else
    ; Update the shadow within the native transfer instead of the game loop.
    php
    pha
if defined("EnableCapacityProbe")
    phx
endif
    lda !Status
    cmp #$0001
    bne .hide
    lda !PlayfieldMode
    and #$0001
    beq .hide
    lda !PlayerHealth
    beq .hide
if defined("EnableCapacityProbe")
    lda.l !CapacityDescriptor
    cmp #$0001
    beq .extended
    lda !PlayerHealth
    cmp #$0004
    bcs .hide
    lda #$0000
    bra .chooseStrip
.extended:
    lda !PlayerHealth
    cmp #$0006
    bcs .hide
    lda #$0009
.chooseStrip:
    clc
    adc !PlayerHealth
    adc !PlayerHealth
    adc !PlayerHealth
    asl
    tax
    lda.l CapacityStrips-6,x
    cmp.l !HealthbarMap
    beq .secondCell
    sta.l !HealthbarMap
.secondCell:
    lda.l CapacityStrips-4,x
    cmp.l !HealthbarMap+2
    beq .thirdCell
    sta.l !HealthbarMap+2
.thirdCell:
    lda.l CapacityStrips-2,x
    cmp.l !HealthbarMap+4
    beq .finish
    sta.l !HealthbarMap+4
    bra .finish
else
    cmp #$0004
    bcs .hide
    asl
    clc
    adc !PlayerHealth
    clc
    adc #$3C00+!FirstGlyph-3
    cmp.l !HealthbarMap
    beq .finish
    sta.l !HealthbarMap
    inc
    sta.l !HealthbarMap+2
    inc
    sta.l !HealthbarMap+4
    bra .finish
endif
.hide:
    lda.l !HealthbarMap
    ora.l !HealthbarMap+2
    ora.l !HealthbarMap+4
    beq .finish
    lda #$0000
    sta.l !HealthbarMap
    sta.l !HealthbarMap+2
    sta.l !HealthbarMap+4
.finish:
if defined("EnableCapacityProbe")
    plx
endif
    pla
    plp
    jmp $8318
endif
endif

if defined("EnableQueuedHeartTrial")
FinishQueuedHealthbar:
    ldy $02BE
    bne .native
    lda.l !HealthbarMap
    bpl .idle
    jmp TransferPendingHealthbar
.native:
    jmp $81BD
.idle:
    clc
    rts
endif

SettleCapePalette:
    ; Both hit-flash branches still execute original code and timing.
    lda !CriticalColor
    beq .red
if defined("EnableCapeOption")
    ; The flag occupies a separate guarded byte outside the H payload.
    lda.l $C093FE
    and #$00FF
    bne .nativeYellow
endif
    lda $0346
    and #$FFFE
    sta $0346
.red:
    jmp $00DA
if defined("EnableCapeOption")
.nativeYellow:
    jmp $00C2
endif

KeepBonusCapeRed:
    jsr $042A
    cpy #$0000
    bne .done
if defined("EnableCapacityProbe")
    lda.l !CapacityDescriptor
    cmp #$0001
    bne .ordinaryBonus
    lda !PlayerHealth
    cmp #$0005
    bne .done
    bra .checkRecovery
.ordinaryBonus:
endif
    lda !PlayerHealth
    cmp #$0003
    bne .done
if defined("EnableCapacityProbe")
.checkRecovery:
endif
    lda !Recovery
    bne .done
if defined("EnableCapeOption")
    lda.l $C093FE
    and #$00FF
    bne .done
endif
    lda #$001C
    sta.l $7E3302
    lda #$0015
    sta.l $7E3304
.done:
    ; The caller immediately loads the original palette timer and updates it.
    rts

HealthbarTiles:
    incbin "snes_bar.2bpp"
HealthbarTilesEnd:

if defined("EnableNativeCapeIconProbe")
DrawNativeCapeOam:
    php
    pha
    lda $066A
    cmp #$0974
    bne .available
    lda $066C
    cmp #$384C
    beq .checkStatus
.available:
    lda $066A
    and #$FF00
    cmp #$F000
    bne .finish
.checkStatus:
    lda !PlayfieldMode
    and #$0001
    beq .hide
    lda !Status
    cmp #$0001
    bne .hide
    lda !PlayerHealth
    beq .hide
    cmp #$0006
    bcs .hide
    lda #$0974
    sta $066A
    ; Tile $4C is the native sixteen-pixel cape from common resource $BB.
    lda #$384C
    sta $066C
    sep #$20
    lda $068D
    and #$3F
    ora #$80
    sta $068D
    rep #$20
    bra .finish
.hide:
    lda $066A
    cmp #$0974
    bne .finish
    lda #$F000
    sta $066A
.finish:
    pla
    plp
    stz $2102
    rts
endif

if defined("EnableLabeledMeter") && not(defined("EnableNativeCapeIconProbe"))
LabeledStrips:
    incbin "snes_labeled_map.bin"
    assert pc() <= !CapacityDescriptor
elseif defined("EnableCapacityProbe") && not(defined("EnableNativeCapeIconProbe"))
CapacityStrips:
    incbin "snes_bar_map.bin"
    assert pc() <= !CapacityDescriptor
endif
assert HealthbarTilesEnd-HealthbarTiles == $0090
assert pc() <= $C09400

if defined("EnableHeartPickup")
if defined("EnableStageArtDma")
    assert pc() <= $C09234
    org $C09234
elseif defined("EnableQueuedHeartTrial")
    assert pc() <= $C09244
    org $C09244
else
    assert pc() <= $C09240
    org $C09240
endif
LoadHeartPickup:
    jsr $514B
    php
    pha
    phx
    lda !PlayfieldMode
    and #$0001
    beq .done
    sep #$20
    lda #$80
    sta $2115
    rep #$20
    ; OBJ bank 1, tile $4E, with the lower pair one tile row later.
    lda #$14E0
    sta $2116
if defined("EnableStageArtDma")
    ldx #HeartPickupTiles
    lda #$0040
    jsr SendStageArt
    lda #$15E0
    sta $2116
    ldx #HeartPickupTiles+$0040
    lda #$0040
    jsr SendStageArt
    lda #$1E40
    sta $2116
    ldx #HeartPickupTiles+$0080
    lda #$0020
    jsr SendStageArt
else
    ldx #$0000
.upper:
    lda.l HeartPickupTiles,x
    sta $2118
    inx #2
    cpx #$0040
    bcc .upper
    lda #$15E0
    sta $2116
.lower:
    lda.l HeartPickupTiles,x
    sta $2118
    inx #2
    cpx #$0080
    bcc .lower
    lda #$1E40
    sta $2116
.small:
    lda.l HeartPickupTiles,x
    sta $2118
    inx #2
    cpx #$00A0
    bcc .small
endif
.done:
    plx
    pla
    plp
    rts
if defined("EnableStageArtDma")
SendStageArt:
    ; Both callers are in the native stage graphics loader.
    ; A holds the byte count and X holds the source in bank C0.
    sta $4305
    stx $4302
    lda #$1801
    sta $4300
    sep #$20
    lda #$C0
    sta $4304
    lda #$01
    sta $420B
    rep #$20
    rts
endif
HeartPickupTiles:
    incbin "snes_heart_pickup.4bpp"
    assert pc()-HeartPickupTiles == $A0
endif

if defined("EnableQueuedHeartTrial")
    assert pc() <= $C09340
TransferPendingHealthbar:
    ; The native queue is empty. Use its DMA channel without adding a record.
    pha
    xba
    and #$007C
    clc
    adc.w #LabeledStrips
    sta $4302
    lda #$000C
    sta $4305
    lda #$1801
    sta $4300
    lda $1309
    clc
    adc #$002D
    sta $2116
    sep #$20
    lda #$80
    sta $2115
    lda #$C0
    sta $4304
    lda #$01
    sta $420B
    rep #$20
    pla
    and #$7FFF
    sta.l !HealthbarMap
    clc
    rts
    assert pc() <= $C09380
endif

if defined("EnableWarmStatusProbe")
    assert pc() <= $C09380
    org $C09380
RestoreWarmStatus:
    ; Credits use a special HUD state. Restore the last ordinary setting
    ; when a new game reinitializes its score.
    lda !Status
    cmp #$FFFF
    bne .resetScore
    lda !PreviousStatus
    and #$0001
    sta !Status
.resetScore:
    lda #$0000
    sta $021E
    rtl
    assert pc() <= !CapacityDescriptor
endif

if defined("EnableQueuedHeartTrial")
    assert pc() <= $C0939A
    org $C0939A
PrepareQueuedHealthbar:
    sta $0202
    php
    pha
    phx
    lda !PlayfieldMode
    lsr
    bcc .done
    ldx #$0000
    lda !Status
    dec
    bne .compare
    lda !PlayerHealth
    beq .compare
    cmp #$0006
    bcs .compare
    lda.l !CapacityDescriptor
    bne .extended
    lda !PlayerHealth
    cmp #$0004
    bcs .compare
    lda #$0000
    bra .index
.extended:
    lda #$0009
.index:
    clc
    adc !PlayerHealth
    adc !PlayerHealth
    adc !PlayerHealth
    asl #2
    tax
.compare:
    txa
    xba
    ora #!FirstGlyph
    eor.l !HealthbarMap
    and #$7FFF
    beq .done
    txa
    xba
    ora #$8000|!FirstGlyph
    sta.l !HealthbarMap
.done:
    plx
    pla
    plp
    rts
    assert pc() <= !CapacityDescriptor
endif
