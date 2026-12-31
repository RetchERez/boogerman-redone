/* Experimental Genesis presentation hook. The gameplay renderer stays stock. */
    .text
    .globl DrawHealthbar
    .equ sat_dma_descriptor, 0xff3832
    .equ last_three_sprites, 0xff16d6
    .equ gameplay_level, 0xff0254
    .equ show_status, 0xff0246
    .equ scene_status, 0xff0a65
    .equ pause_status, 0xff0285
    .equ player_health, 0xff1a3e

DrawHealthbar:
    move.w %sr, -(%sp)
    cmpi.w #6, gameplay_level
    blo.w .native
    btst #0, scene_status
    beq.w .native
    tst.w show_status
    beq.w .native
    btst #4, pause_status
    bne.w .native
    /* Require a native offscreen sentinel in every selected entry. */
    cmpi.w #0x0180, last_three_sprites
    bne.w .native
    cmpi.w #0x0180, last_three_sprites+8
    bne.w .native
    cmpi.w #0x0180, last_three_sprites+16
    bne.w .native
    move.l %d0, -(%sp)
    move.w player_health, %d0
    subq.w #1, %d0
    cmpi.w #2, %d0
    bhi.w .invalid_hp
    /* Save the native SAT source verbatim. Links are preserved during the copy. */
    move.l last_three_sprites+20, -(%sp)
    move.l last_three_sprites+16, -(%sp)
    move.l last_three_sprites+12, -(%sp)
    move.l last_three_sprites+8, -(%sp)
    move.l last_three_sprites+4, -(%sp)
    move.l last_three_sprites, -(%sp)
    lea Pips(%pc), %a0
    lsl.w #4, %d0
    adda.w %d0, %a0
    move.l (%a0)+, last_three_sprites+4
    move.l (%a0)+, last_three_sprites+12
    move.l (%a0), last_three_sprites+20
    move.w #0x0084, last_three_sprites
    move.w #0x0084, last_three_sprites+8
    move.w #0x0084, last_three_sprites+16
    clr.b last_three_sprites+2
    clr.b last_three_sprites+10
    clr.b last_three_sprites+18
    move.l 24(%sp), %d0
    move.w 28(%sp), %ccr
    lea sat_dma_descriptor, %a0
    jsr native_dma
    move.w %sr, -(%sp)
    move.l 2(%sp), last_three_sprites
    move.l 6(%sp), last_three_sprites+4
    move.l 10(%sp), last_three_sprites+8
    move.l 14(%sp), last_three_sprites+12
    move.l 18(%sp), last_three_sprites+16
    move.l 22(%sp), last_three_sprites+20
    move.w (%sp)+, %ccr
    lea 30(%sp), %sp
    rts
.invalid_hp:
    move.l (%sp)+, %d0
.native:
    move.w (%sp)+, %ccr
    lea sat_dma_descriptor, %a0
    jmp native_dma

Pips:
    .word 0x86d5,0x0114, 0x86d6,0x011c, 0x86d6,0x0124, 0,0
    .word 0x86d5,0x0114, 0x86d5,0x011c, 0x86d6,0x0124, 0,0
    .word 0x86d5,0x0114, 0x86d5,0x011c, 0x86f1,0x0124, 0,0
