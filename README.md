<p align="center"><img src="docs/img/banner.jpg" alt="MIDISTOMP MOD v2.0 on the screen of a Zoom MultiStomp" width="720"></p>

<h1 align="center">MIDISTOMP 2.0</h1>

<p align="center"><b>Custom firmware that turns a Zoom MultiStomp pedal into a performance instrument:<br>
effect chain routing, a looper, Perform mode, mastering meters, and full MIDI control.</b></p>

<p align="center"><a href="docs/user-guide.md"><b>User guide</b></a> ·
<a href="https://github.com/matujuice/zoom-ms-midistomp/releases">Download</a> ·
<a href="docs/user-guide.md#8-midi-and-the-cc-chart">MIDI chart</a> ·
<a href="#demo">Demo</a> ·
<a href="#custom-effects">Effects</a> ·
<a href="#whats-next">Roadmap</a> ·
<a href="#feedback-and-support">Feedback</a></p>

<p align="center">MIDISTOMP is free and made by one person with one pedal. If it makes your pedal more fun, a coffee keeps it going:</p>
<h3 align="center">💙 <a href="https://paypal.me/matujuice">PayPal</a> · ☕ <a href="https://buymeacoffee.com/matujuice">Buy Me a Coffee</a></h3>

<p align="center"><img src="docs/img/cover.jpg" alt="A Zoom MS-70CDR running MIDISTOMP, KALEIDO on the screen, wrapped in orange cables" width="720"></p>

## New here?

MIDISTOMP replaces the operating system of a Zoom **MS-50G, MS-60B or MS-70CDR** (the original models, not the
Plus or the Four series). The pedal keeps working the way you know: same effects, same patches, same knobs. On top
of that it gets new screens, new routing and full MIDI control from a DAW, an app or a drum machine. Same little
pedal, a lot more tricks.

To install it you need the pedal, a USB cable, a computer (Windows or Mac) and Zoom's free official updater. To play
it over MIDI you also need something that talks USB MIDI: a computer, an iPhone or iPad, or a USB-MIDI host box for
gear with DIN jacks. Your patches and installed effects are kept, and you can always go back to stock with Zoom's own
updater.

## What 2.0 adds

<p align="center"><img src="docs/img/mixer-chain.png" alt="Effect Chain screen with ROUTE, two parallel buses and MIX" width="200"> <img src="docs/img/perform.png" alt="PERFORM MODE" width="200"> <img src="docs/img/looper.png" alt="GRDLOOP recording, with the loop bar MIDISTOMP draws" width="200"></p>
<p align="center"><img src="docs/img/master.png" alt="MASTER SPECTRUM page" width="200"> <img src="docs/img/kaleido.png" alt="MASTER KALEIDO visual" width="200"> <img src="docs/img/system-load.png" alt="SYSTEM LOAD page" width="200"></p>

| Feature | What it does |
|---|---|
| **EFFECT CHAIN ROUTING** | Your chain can branch now. `[ROUTE]` splits it into two parallel buses and `[MIX]` brings them back together, with crossfade, levels, mute and solo per bus. The nodes don't take effect slots, so you still get 6 effects. On the MS-70CDR (SETTINGS > INPUT: STEREO) Split sends L to bus A and R to bus B, and the output can send bus A left and bus B right. A safety limiter at the very end catches level boosts, so the output never clips. |
| **PERFORM MODE** | Turn the pedal into an instrument: every knob, press and the footswitch gets a target (an effect knob, a routing control or the looper). Moves can wait for the next beat, bar or cycle, glide over time, and fire a follow move later. |
| **LOOPER** | GRDLOOP: a tempo-synced looper that records whole bars, with latched rolls (1/2 to 1/32), and keeps playing after MIDI Stop if you want. It works seamlessly with Perform mode, so a knob or the footswitch can record, roll and drop on the grid. |
| **MASTER** | Studio meters in a stompbox: SPECTRUM, SCOPE with a tuner, STEREO, LOUDNESS (LUFS), IN METER and OUT METER. Free while it's closed. |
| **KALEIDO** | A full-screen visual that dances to your sound and flashes on every beat of the MIDI clock. Pure fun. |
| **DSP 300** | The pedal's DSP limit goes from 225 to 300, so heavier patches fit. A counter in the MENU title bar shows the patch's DSP (`DSP 135/300`) and the CPU load. |
| **SYSTEM** | The old VERSION screen grows up: the version, the CPU load, the load of each effect, and how much each part of MIDISTOMP costs. Handy for finding what makes a heavy patch heavy. |

Everything is saved in the patch: routing, levels, the looper settings and the Perform setup.

## MIDI

<p align="center"><img src="docs/img/midi-menu.png" alt="MIDI menu" width="260"> <img src="docs/img/tempo-midi-clock.png" alt="Tempo screen with MIDI clock" width="260"></p>

| Message | What it does |
|---|---|
| **Program Change** | loads patches from a DAW, an app or a drum machine |
| **Control Change** | effects 1-6 on/off and every knob, see the [CC chart](docs/user-guide.md#8-midi-and-the-cc-chart) |
| **MIDI clock + Start/Stop** | tempo-synced effects follow your clock; custom effects stay on the beat |
| **Patch up/down by CC** | CC 80 / 81 load the previous / next patch |
| **Tap tempo by CC** | CC 82 taps the tempo, without the tempo screen |
| **MIDI menu** | receive on/off per message type, MIDI channel, PC numbering |

## QOL improvements

Small things that make the stock pedal nicer to live with.

<p align="center"><img src="docs/img/effect-select.png" alt="ADD EFFECT UNIT: the MS-50G category screen" width="260"> <img src="docs/img/settings-2.png" alt="SETTINGS: HOLD FOR, TUNER OUT, POWER SAVE, AUTO SAVE" width="260"></p>

| Change | What it does |
|---|---|
| **Tempo Lock** | set the tempo by turning the knob or tapping, and keep one tempo across patches |
| **Fast knobs** | Perform, node and tempo knobs take bigger steps when turned fast, like the stock effect knobs |
| **HOLD FOR** | a footswitch hold opens the tuner or the tempo, or flips the effect only while held |
| **Faster scrolling** | on the effect select (carousel) screen, left/right scroll faster and wrap around from the last effect to the first |
| **Button combos** | down + right = tuner, down + left = tempo |
| **EXIT goes back** | EXIT returns to the MENU entry you left |
| **INPUT MONO/STEREO** | tell the pedal which input it has, in SETTINGS |
| **IDLE KALEIDO** | KALEIDO as a screen saver: at power-on and after 10 s to 2 min untouched, in SETTINGS |
| **Levels up to 150** | Input and Master levels go past unity (100) |
| **MS-50G effect select** | the category screen is the MS-50G's: DYN/FLTR, OD/DIST, AMP, MOD/SFX, DLY/REV and EXIT |

## Custom effects

<p align="center"><img alt="effects pack cover v2 0" src="https://github.com/user-attachments/assets/2f8fa485-b7cb-44c6-ad30-2468fd3668cd" width="720"></p>

**MIDISTOMP is at its best with the free custom effects from
[zoom-ms-zdl-effects-pack](https://github.com/matujuice/zoom-ms-zdl-effects-pack).**

Stock Zoom effects work fine: MIDI clock sets their tempo and CC moves their knobs. But they were made long before
this firmware: they don't know about MIDI Start/Stop, some delays cut out when the tempo changes, and nothing lines
up to the bar.

The effects in the pack are built around MIDISTOMP. They follow the pedal's tempo with no Tempo knob, lock to the
clock's grid, restart on the downbeat when your DAW or drum machine sends Start, and keep running after Stop.
Synced gates, pitch shifters, delays, filters, the looper, a choir and more. New effects keep coming.

[Get the effects](https://github.com/matujuice/zoom-ms-zdl-effects-pack) · [What each knob does](https://github.com/matujuice/zoom-ms-zdl-effects-pack/blob/main/docs/EFFECTS.md)

## Demo

<p align="center"><a href="https://www.youtube.com/watch?v=YFTa55yCxsM"><img src="https://img.youtube.com/vi/YFTa55yCxsM/hqdefault.jpg" alt="MIDISTOMP demo video on YouTube" width="560"></a></p>

<p align="center">MIDISTOMP on an MS-60B, sequenced on a Digitakt through Loopy Pro. In line effects on a Meeblip Triode. Click to watch on YouTube.</p>

## Compatibility

| Pedal | Status |
|---|---|
| **MS-70CDR** | tested, with stereo input |
| **MS-60B** | tested (v1.2), mono input |
| **MS-50G** | tested (v2.0, and v1.2 from a Mac), mono input |
| MS-50G+, MS-70CDR+, MS-200D+ and the Four series | not supported: different hardware |

One build runs on all three pedals. It is made from Zoom's MS-70CDR 2.10 firmware; the builder asks which pedal you
have, so the pedal keeps reporting its own model over USB. If you run it on a pedal not listed as tested, please
[tell me how it went](https://github.com/matujuice/zoom-ms-midistomp/issues).

## Install

Your patches are kept, but back them up first anyway, just in case (with your usual patch editor).

1. Download [Zoom's official **MS-70CDR 2.10** updater](https://zoomcorp.com/en/us/multi-effects/multistomp-pedals/ms-70cdr/ms-70cdr-support/).
   Use it for every pedal, also the MS-50G and MS-60B.
2. Download **MIDISTOMP-builder-Windows.exe** from the [releases](https://github.com/matujuice/zoom-ms-midistomp/releases).
   In File Explorer, drag Zoom's updater (`ZOOM MS-70CDR v2.10 Updater.exe`) and drop it on the builder's icon.
   A window asks which pedal you will flash: click yours and press **Next**, so the pedal keeps reporting its own
   model. Then it writes two files in the same folder: **MIDISTOMP V2.0 Updater.exe** (stock clock, the one to use) and
   **MIDISTOMP V2.0 Updater (408MHz OC).exe**, an opt-in overclock build for pedals already tested at 408 MHz
   (MS-70CDR, MS-60B, MS-50G so far) — see [Overclock](docs/user-guide.md#overclock-opt-in-408-mhz).
3. Hold the up and down keys while you plug in USB, then run the MIDISTOMP updater you chose.
4. On the pedal, go to MENU > SETTINGS > **INPUT** and choose your input: **STEREO** on an MS-70CDR (needed for the
   Split routing modes), **MONO** on the MS-50G and MS-60B.

Full steps, Mac and Linux, and recovery are in the [user guide](docs/user-guide.md#2-install-and-recovery).

**On a Mac:** the same, with Zoom's **Mac** updater and **MIDISTOMP-builder-Mac** from the
[releases](https://github.com/matujuice/zoom-ms-midistomp/releases) (AppleSilicon or Intel, to match your Mac): open
the builder and drag Zoom's updater app into its window. It writes and signs the MIDISTOMP updater app. Tested on an
MS-50G from an Apple Silicon Mac. Details in [On a Mac](docs/user-guide.md#on-a-mac).

## FAQ and troubleshooting

- **Can it brick my pedal?** The updater never rewrites the bootloader, so update mode (up + down while plugging
  in USB) always works and you can flash again. Read [docs/safety.md](docs/safety.md) first.
- **How do I go back to stock?** Enter update mode and run Zoom's original updater for your pedal. See
  [Recovery](docs/user-guide.md#recovery-and-going-back-to-stock).
- **Does it work on a Mac?** Yes, use MIDISTOMP-builder-Mac with Zoom's Mac updater. See [On a Mac](docs/user-guide.md#on-a-mac).
- **Do my effects and patches survive?** Yes, the effects area is never touched.
- **Which effects work?** All stock effects, and every effect in the pack. Effect Manager keeps working.
- **No MIDI jacks?** MIDI runs over USB: plug into a computer or an iPhone/iPad, or use a USB-MIDI host box for
  hardware with DIN MIDI.
- **Why do I need Zoom's updater?** Zoom's firmware can't be shared here; the builder only changes your own copy.
- **Something is wrong.** [Open an issue](https://github.com/matujuice/zoom-ms-midistomp/issues) with your pedal, your
  MIDISTOMP version, what you did and what happened.

## What's next

- **More than 6 effects per patch**, limited only by the DSP.
- **PERFORM per gesture:** a different effect and parameter for each press, hold or turn (to be tested).
- **Modwerk integration:** the MIDISTOMP firmware mods and the effects pack inside Modwerk, so you pick the mods and effects you want and flash them from the browser, without Python or a builder.
- **More stereo effects** in the pack.

Want something else? [Open an issue](https://github.com/matujuice/zoom-ms-midistomp/issues) and tell me.

## Feedback and support

MIDISTOMP is made by one person with one pedal, so every report helps a lot. If something doesn't work, looks wrong,
or you have an idea, please [open an issue](https://github.com/matujuice/zoom-ms-midistomp/issues). Reports from
MS-50G and MS-60B owners are especially welcome.

MIDISTOMP is free. If it's useful to you, you can buy me a coffee:

### 💙 [PayPal](https://paypal.me/matujuice) · ☕ [Buy Me a Coffee](https://buymeacoffee.com/matujuice)

---

## For developers

MIDISTOMP is built by patching Zoom's OS. The three pedals share one platform (the same `.ZDL` effect modules for
the TI C6000 DSP and the same updater layout), so this repo is one codebase with a build config per pedal in
[`models/`](models/).

- [Build and flash](docs/flashing.md) · [Roadmap](docs/dev/roadmap.md) · [How work is organized](docs/dev/workflow.md) · [Safety](docs/safety.md)
- **Contributing:** issues and pull requests are welcome. Run `pip install -e '.[midi,dev]'` and `pytest` before
  you send one, and say which pedal you tested on.
- **Related projects:**
  - [ZoomMultistompZDL](https://github.com/themanro/ZoomMultistompZDL) (MIT): ZDL format, custom effect linker, loader safety notes.
  - [Zoom-Firmware-Editor](https://github.com/Barsik-Barbosik/Zoom-Firmware-Editor) (MIT): updater flash layout.
  - [zoom-zt2](https://github.com/mungewell/zoom-zt2): SysEx file transfer for the newer pedals.
- **License:** [MIT](LICENSE).

## Credits

- [ZoomMultistompZDL](https://github.com/themanro/ZoomMultistompZDL) by Roman Rusinov (themanro): the ZDL format,
  the custom effect linker and the loader safety notes.
- [Zoom-Firmware-Editor](https://github.com/Barsik-Barbosik/Zoom-Firmware-Editor) by Barsik-Barbosik: the updater
  flash layout.
- [zoom-zt2](https://github.com/mungewell/zoom-zt2) by mungewell: SysEx file transfer.
- Alexander Lim (leemuzkho). The overclock's clock recipe and speed table come from his research. Also the live
  screens and the zvis kit, the pedal's DSP limit, and the write-up on the MS-series' DSP power sag under
  input-impedance load.
- [Senty3kat](https://github.com/Senty3kat): the flash and LCD bus dividers that fixed the overclock freeze and set
  the 408 MHz values come from his [DialUp CFW](https://github.com/Senty3kat/dialup5-cfw), and v2.0.5's mixer fixes
  were tested on his [zoom-ms-emulator](https://github.com/Senty3kat/zoom-ms-emulator). Also see his
  [Vocowder ZDL](https://github.com/Senty3kat/Vocowder-ZDL-MS70CDR) and [Doom](https://github.com/Senty3kat/zoom-ms-doom-cfw).
- Testers: Jannik Aßfalg, Roman Rusinov, nilsjesper and Snozaz. Thank you for flashing betas onto your pedals.
- Issue reports and ideas behind this release: [amr66](https://github.com/amr66) (Program Change patch name, #87),
  [KohutYan](https://github.com/KohutYan) (NaN across buses, #90, and PR 91), [gramclark](https://github.com/gramclark)
  (Line Selector routing, #97), and nilsjesper for the MS-50G overclock freeze tests (#79).

> Not affiliated with or supported by Zoom. Flashing modified firmware can brick a pedal.

<p align="center"><img src="docs/img/kaleido-grid.png" alt="Thirty KALEIDO frames on one LCD" width="720"></p>
