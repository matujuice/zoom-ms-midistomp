# Testing DSP cost

How to measure what an effect really costs on the DSP, on the emulator and on a real pedal.
Measure on the emulator first, then check a few effects on a real pedal.

## What gets measured

MIDISTOMP firmware has a timing counter (`asm/diag/diag.c`). Send SysEx 06 and it replies
with 47 and the numbers from the last window of 4096 audio blocks (about 0.74 s):

| Word | Meaning |
|---|---|
| `cyc1`..`cyc6` | average cycles of slot 1..6 per block |
| `cmax1`..`cmax6` | worst block of slot 1..6 in the window |
| `cyc0` | the OS's own work per block |
| `late` | blocks that started late in the window (crackle) |
| `period` | cycles per block at the clock in use |
| `dsp1`..`dsp6` | the cost each slot declares (the float the DSP Full check adds up, x10) |

One block is 8 samples. To get the load:

- load at 300 MHz (the stock clock) = `cyc1 x 100 / 54422`
- load at the clock in use = `cyc1 x 100 / period` (period is 65306 at 360 MHz, 74014 at 408)

Use the 300 MHz number when you compare results. Then results from pedals at different
clocks can be compared directly.

`dsp_cost` in a pack manifest should be about 10 x the average load (Choral: 16.5% -> 165).
Stock effects declare about 5.5x, so pack effects are on the safe side.

## On the emulator

Use [Senty3kat/zoom-ms-emulator](https://github.com/Senty3kat/zoom-ms-emulator) with the
whole firmware (`c6xboot`), not the standalone ZDL runner (`c6xzdl`). The standalone runner
reads 1.2-2x too high, and not by the same factor each time. The firmware runner matched a
real MS-70CDR within about 7%.

1. Build MIDISTOMP for your pedal from your own Zoom updater (see `docs/flashing.md`). Use the
   built `main_OS.bin`. Never commit or share it: it is Zoom's code.
2. Write a MIDI script. Each line is a time in ms, then one SysEx message:

   ```
   4000 F0 52 00 61 50 F7          editor mode on
   4200 F0 52 00 61 28 ... F7      load a patch into the edit buffer (one effect in slot 1)
   5900 F0 7D 4D 53 54 06 00 F7    ask for the numbers (the last byte is any tag, 0-127)
   6000 F0 52 00 61 31 00 02 vv vv F7   knob 1 to value vv (7-bit low, high)
   7700 F0 7D 4D 53 54 06 01 F7
   ```

   Wait about 4 s for boot. After each change, wait 1.7 s before you ask, so a whole window
   has passed. The patch layout and `pack7` are in `scripts/dsp_bench.py` (`build_chain`).
3. Run it with a test tone, so effects that react to level do real work:

   ```
   c6xboot main_OS.bin -s 12 -q -flashfast -sine 220 0.3 -midifile script.txt
   ```

   The replies go to `midi.txt`, on lines with `<- F0 7D 4D 53 54 47`. Decode them with
   `parse_bench()` from `scripts/dsp_bench.py`.
4. For many effects, split them into a few scripts and run one emulator per script in
   parallel. All 132 stock MS-70CDR effects take a few minutes this way.

## On the pedal

`scripts/dsp_bench.py` does the same over USB MIDI (needs mido and python-rtmidi; close the
editor and Effect Manager first). It writes only the edit buffer, never the stored patch, and
puts the edit buffer back at the end.

```
py scripts/dsp_bench.py sweep --only Choral --csv choral.csv   each effect alone, on, off, every knob
py scripts/dsp_bench.py chain Washout LOUDER GRDLOOP            one chain as loaded
py scripts/dsp_bench.py watch --seconds 60                      the current patch while you play
```

Add `--dry-run` to print the SysEx without a pedal. Run `watch` while you play with PERFORM
and the looper running. That is the real worst case, and the emulator cannot do it.

## Rules that keep the numbers honest

- Measure each effect alone in slot 1, at default knobs, with signal going in.
- Measure on and off. Stock effects cost the same when bypassed. Pack effects should drop.
- Sweep every knob from min to max. Some effects cost much more at one end, and some cost
  more while a knob is moving (the Washout edit path): use `cmax` and `late` for that.
- Use `cyc` (average) for `dsp_cost`. Use `cmax` and `late` to find crackle.
- Check 3 or more effects on a real pedal, a light one and a heavy one included. If the
  emulator and the pedal differ by more than about 10%, trust the pedal and find out why.
- A full chain costs more than the slots added up: the OS (`cyc0`) and the memory traffic
  grow with it. Test the chains people really use with `chain` or `watch`.

## Reference (MS-70CDR 2.10, December 2026)

| Effect | Pedal | Emulator |
|---|---|---|
| DriveEcho | 32.7% | 33.9% |
| HD Hall | 14.4% | 14.1% |
| SpaceHole | 18.9% | 17.7% |

Load at 300 MHz, default knobs, 220 Hz tone. The heaviest stock effects are DriveEcho (34%),
ParticleR (33%), TremDelay (30%) and ShimmerRv (29%).
