; Private comparison fixture. The verified SNES pickup helper still owns this span.
hirom
org $C010C4
CapePickup:
    stz $023A
    stz $0238
    lda $0EF8
    cmp #$0004
    bcs .bonus
    adc #$0002
    cmp #$0005
    bcc .store
    dec
.store:
    sta $0EF8
    lda #$0001
    trb $0346
    bra .done
.bonus:
    lda #$0005
    sta $0EF8
    lda #$FFFE
    sta $023A
    lda #$0001
    tsb $0346
.done:
    assert pc() == $C010F8
    rtl
