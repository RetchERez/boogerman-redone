    .text
    .globl CapeRecoveryPlusTwo
CapeRecoveryPlusTwo:
    cmpi.w #1, 0xff1a3e
    bne.s .restoreFour
    move.w #3, 0xff1a3e
    rts
.restoreFour:
    move.w #4, 0xff1a3e
    rts
