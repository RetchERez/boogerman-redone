    .text
    .globl DeodorAntContact
DeodorAntContact:
    move.w #1, %d0
    jsr 0x0036ba
    move.w %sr, -(%sp)
    tst.w 0xff1a3e
    bne.s .return
    clr.b 0xff023e
.return:
    move.w (%sp)+, %sr
    rts
