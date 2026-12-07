; Arena NaN poisoning & parallel bus NaN propagation fix, MS-70CDR 2.10 OS.
;
; Two defences (upstream issue #99):
;   1. slot_load_hook (vector +0, hooked from load_slot_effect 0xC00AF2E4):
;      Unsealed third-party ZDLs (ZoomMultistompZDL, MarcFuentes) store raw
;      integers (-1 = 0xFFFFFFFF = -NaN) and 32-bit PRNG states at ctx[3]
;      (the per-slot SDRAM arena, 0xC00EE430 + 12*slot: base +0, end +4,
;      span +8). Stock Zoom delays/reverbs do not clear their delay lines in
;      on_load, so loading one into that slot circulates NaN forever. Whenever
;      a non-empty effect ID (B4 != 0) differs from last_id[slot], zero that
;      slot's SDRAM arena via OS vectorized memset (0xC00DBAE0) before
;      load_slot_effect proceeds. The slot's FX_TABLE entry is NOT touched:
;      the OS callers own the mute / unmute protocol (0xC00D7B4C / 0xC00D7B20).
;
;   2. sanitize_f_and_ret (vector +8, hooked from mixer-m2 run() epilogue at
;      0xC0105008):
;      In Parallel / Split routing, engine_run sums G_CA * A[i] + G_CB * F[i].
;      In IEEE-754, 0.0f * NaN == NaN, so a NaN on a zero-gain / muted bus
;      poisons the clean bus before limit() runs. Scrubbing F[0..15]
;      (0x11F03738) at the exit of run() zeroes any sample whose magnitude bits
;      exceed 1e30f ((bits & 0x7FFFFFFF) >u 0x7149F2CA, matching limit()) on
;      each bus independently before A[] and F[] are combined.
;
; Loaded in DDR at 0xC00F2E60 (free gap 0xC00F2E60-0xC00F3000 after pc-show-name).

        .equ    PUSH_RTS,    0xC00E14C0     ; __c6xabi_push_rts (pushes B14, A15:A10, B13:B10, B3:B2; returns to A3)
        .equ    LOAD_CONT,   0xC00AF2E8     ; instruction after callp at 0xC00AF2E4
        .equ    OS_MEMSET,   0xC00DBAE0     ; memset(A4=dst, B4=val, A6=len), keeps A10-A15, B10-B15
        .equ    ARENA_DESC,  0xC00EE430     ; 6 x {base, end, span} (12 B each)
        .equ    ARENA_MIN,   0xC0200000     ; lowest valid SDRAM arena address
        .equ    SPAN_MAX,    0x00100000     ; 1 MB sanity cap (stock span = 0x000AC440)
        .equ    F_BUF,       0x11F03738     ; ctx[5]: 16 stereo block floats (8-byte aligned)
        .equ    MAX_FINITE,  0x7149F2CA     ; IEEE-754 bits of 1e30f (same threshold as limit())

        .text
        .nocmp
        .global vectors
vectors:
        b       .S2     slot_load_hook      ; +0 (0xC00F2E60)
        nop     5
        b       .S2     sanitize_f_and_ret  ; +8 (0xC00F2E68)
        nop     5

slot_load_hook:
        mvkl    .S2     PUSH_RTS, b5        ; push B14, A15:A10, B13:B10, B3:B2 onto B15
        mvkh    .S2     PUSH_RTS, b5
        b       .S2     b5
        mvkl    .S1     pushed, a3
        mvkh    .S1     pushed, a3
        nop     3
pushed:
        mv      .L1     a4, a10             ; A10 = slot (callee-saved across OS_MEMSET)
||      mv      .L2     b4, b10             ; B10 = new_fx_id (callee-saved across OS_MEMSET)
        mvk     .L1     6, a0
        cmpgtu  .L1     a0, a10, a0         ; A0 = (6 >u slot), i.e. slot in 0..5
  [!a0] b       .S1     slot_done
        nop     5

        mvkl    .S1     last_id, a5
        mvkh    .S1     last_id, a5
        ldw     .D1T2   *+a5[a10], b5       ; B5 = last_id[slot]
        nop     4
        stw     .D1T2   b10, *+a5[a10]      ; last_id[slot] = new_fx_id (including 0)

        mv      .L2     b10, b0             ; new_fx_id == 0 -> empty slot, skip wipe
  [!b0] b       .S1     slot_done
        nop     5

        cmpeq   .L2     b10, b5, b0         ; same effect ID -> keep arena state, skip wipe
  [b0]  b       .S1     slot_done
        nop     5

        shl     .S1     a10, 3, a5          ; 8 * slot
        shl     .S1     a10, 2, a6          ; 4 * slot
        add     .L1     a5, a6, a5          ; 12 * slot
        mvkl    .S1     ARENA_DESC, a6
        mvkh    .S1     ARENA_DESC, a6
        add     .L1     a6, a5, a5
        ldw     .D1T1   *+a5(0), a4         ; A4 = base
        ldw     .D1T1   *+a5(8), a6         ; A6 = span
        nop     4

        mvkl    .S1     ARENA_MIN, a5       ; sanity: base >= 0xC0200000
        mvkh    .S1     ARENA_MIN, a5
        cmpltu  .L1     a4, a5, a0
  [a0]  b       .S1     slot_done
        nop     5

        mv      .L1     a6, a0              ; sanity: span != 0
  [!a0] b       .S1     slot_done
        nop     5

        mvkl    .S1     SPAN_MAX, a5        ; sanity: span <= 0x00100000
        mvkh    .S1     SPAN_MAX, a5
        cmpgtu  .L1     a6, a5, a0
  [a0]  b       .S1     slot_done
        nop     5

        mvkl    .S2     OS_MEMSET, b5       ; memset(A4=base, B4=0, A6=span)
        mvkh    .S2     OS_MEMSET, b5
        b       .S2     b5
        mvkl    .S2     slot_done, b3
        mvkh    .S2     slot_done, b3
        mvk     .L2     0, b4
        nop     2

slot_done:
        mvkl    .S2     LOAD_CONT, b5
        mvkh    .S2     LOAD_CONT, b5
        b       .S2     b5
        mv      .L1     a10, a4             ; restore slot
||      mv      .L2     b10, b4             ; restore new_fx_id
        nop     4

sanitize_f_and_ret:
        mvkl    .S1     F_BUF, a4           ; A4 = &F[0] (0x11F03738)
        mvkh    .S1     F_BUF, a4
        mvkl    .S1     MAX_FINITE, a6      ; A6 = 0x7149F2CA (1e30f)
        mvkh    .S1     MAX_FINITE, a6
        mvk     .L2     8, b0               ; 8 pairs = 16 floats
        mvk     .L1     0, a7               ; 0.0f
san_loop:
        lddw    .D1T1   *a4, a3:a2          ; A2 = F[2k], A3 = F[2k+1]
        sub     .L2     b0, 1, b0
        nop     3
        clr     .S1     a2, 31, 31, a5      ; |F[2k]| bits
        cmpgtu  .L1     a5, a6, a0          ; !(fabsf(F[2k]) <= 1e30f)
  [a0]  mv      .L1     a7, a2
        clr     .S1     a3, 31, 31, a5      ; |F[2k+1]| bits
        cmpgtu  .L1     a5, a6, a1          ; !(fabsf(F[2k+1]) <= 1e30f)
  [a1]  mv      .L1     a7, a3
        stdw    .D1T1   a3:a2, *a4++[1]
  [b0]  b       .S2     san_loop
        nop     5

        b       .S2     b3                  ; return to engine_run
        nop     5

last_id:
        .word   0, 0, 0, 0, 0, 0
        .word   0x4E414E46                  ; "NANF" end mark so trailing zero words are kept
