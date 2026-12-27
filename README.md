# Velion Corne

**The Velion configuration for the [Corne](https://github.com/foostan/crkbd) split keyboard**: a QMK keymap built around macOS and the Latin American layout, an animated **VELION** logo on the OLED, a visual map of every layer, and a typing trainer that teaches the layout key by key.

<p align="center">
  <img src="docs/img/oled-logo.png" alt="Animated Velion orb and VELION wordmark on the right OLED" height="260">
</p>

Made by [Velion](https://github.com/Velion-SpA) for the Corne rev1 (Pro Micro / ATmega32U4) with QMK + VIA.

## What's inside

| Path | What it is |
|---|---|
| `layout.js` | Single source of truth for the layout. The mockup and the trainer read it. |
| `mockup.html` | Visual map of all six layers. Open it in a browser. |
| `trainer/` | TypingClub-style trainer for this layout. Open `trainer/index.html`. |
| `firmware/` | QMK keymap (`firmware/velion`) plus build and flash scripts. |
| `oled/` | Generator and data for the animated Velion logo. |
| `docs/upgrades.md` | Research on controller swaps, color displays and going wireless. |

## The layout

![Layer map](docs/img/mockup.png)

- **Base:** QWERTY with Ñ. Space and Enter sit on the big inner thumb keys. Holding left Shift alone for about half a second toggles Caps Lock.
- **Middle thumbs:** tap to toggle a layer, hold for a momentary one.
  - Left: tap for **Navegación** (arrows on I J K L), hold for **Números** (numpad on the right hand, 0 on the right thumb).
  - Right: tap for **Sistema** (F-keys, macOS screenshots and shortcuts, media, `BOOT`), hold for **Símbolos** (brackets and signs on the left hand).
  - From Navegación or Sistema, the other middle thumb opens **Capa 3** (fixed numpad and lighting controls).
- **Symbols for macOS:** every symbol is mapped for the macOS *Latin American* input source, which differs from the Windows layout QMK assumes.
- **OLEDs:** the left screen shows status (layer, modifiers, Caps Lock, WPM). The right screen shows the animated Velion orb and wordmark.
- **Lighting:** solid Velion cyan on Base, a distinct color per layer, and brightness capped for the controller's safety.

## Typing trainer

![Typing trainer](docs/img/trainer.png)

The trainer has:

- 45 progressive lessons, from the home row to code snippets.
- An on-screen Corne that highlights the next key and any key you need to hold, plus a finger guide.
- Stars, badges, a WPM history and a per-key accuracy heatmap.
- Playback of your attempts, timed tests and a small game.

Everything is derived from `layout.js`, so it follows your changes. No build step: open `trainer/index.html`.

## Build and flash

Requirements: the [QMK CLI](https://docs.qmk.fm/newbs_getting_started) with a `~/qmk_firmware` checkout, and Python 3.

```sh
python3 -m venv .venv && .venv/bin/pip install hidapi   # once, used to reset the VIA keymap
bash firmware/build.sh                                  # compile (must stay under 28,672 bytes)
bash firmware/flash.sh                                  # flash one half, then reset and verify VIA
```

Flash **one half at a time**, with the cable between the halves **disconnected** and only that half on USB. Halves running different firmware stall each other.

To enter the bootloader, do one of these:

- Tap the right middle thumb (Sistema) and press the top-left key (`BOOT`).
- Double-tap the reset button on the PCB quickly. A single tap opens the bootloader for less than a second.

Reconnect the halves afterwards, with USB on the **left** half.

## macOS notes

- **Keyboard type:** macOS must treat the Corne as an **ISO** keyboard, otherwise `<` and `>` cannot be typed. If they come out as `|` and `°`, go to System Settings → Keyboard → "Change Keyboard Type…" and choose ISO.
- **Line navigation:** in Navegación, "line start/end" send `⌘←` / `⌘→`, because Home and End do not move the cursor in most macOS apps.

## License

The code is under the [MIT License](LICENSE). The Velion name and logo artwork are trademarks of Velion SpA and are not covered by the MIT License (see [LICENSE](LICENSE)).
