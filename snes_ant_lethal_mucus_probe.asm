; Private comparison of lethal and nonlethal native Deodor Ant contact.
hirom

assert read4($C1F978) == $8D0000A9, "Unexpected native mucus clear"
assert read2($C1F97C) == $0224, "Unexpected native mucus address"
assert read4($C1F97E) == $850001A9, "Unexpected contact damage value"
assert read4($C1F983) == $C010F922, "Unexpected contact damage call"

org $C1F978
    jsl DeodorAntContact
    nop #11

org $C093C0
DeodorAntContact:
    lda #$0001
    sta $28
    jsl $C010F9
    php
    pha
    lda $0EF8
    bne .return
    stz $0224
.return:
    pla
    plp
    rtl
    assert pc() <= $C093FC
