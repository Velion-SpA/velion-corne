# Velion Corne

**The Velion configuration for the [Corne](https://github.com/foostan/crkbd) split keyboard**: a QMK keymap for macOS, Windows and Linux with the Latin American layout, an animated **VELION** logo on the OLED, a visual map of every layer, and a typing trainer that teaches the layout key by key.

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
| `oled/` | Generators and data for the OLED artwork (animated logo, status screen, font). |
| `host/` | macOS companion that sends the clock, CPU, RAM and now-playing track to the left OLED. |
| `docs/upgrades.md` | Research on controller swaps, color displays and going wireless. |

## The layout

![Layer map](docs/img/mockup.png)

- **Base:** QWERTY with Ñ. Space and Enter sit on the big inner thumb keys. Holding left Shift alone for about half a second toggles Caps Lock.
- **Middle thumbs:** tap to toggle a layer, hold for a momentary one.
  - Left: tap for **Navegación** (arrows on I J K L), hold for **Números** (numpad on the right hand, 0 on the right thumb).
  - Right: tap for **Sistema** (F-keys, macOS screenshots and shortcuts, media, `BOOT`), hold for **Símbolos** (brackets and signs on the left hand).
  - From Navegación or Sistema, the other middle thumb opens **Capa 3** (fixed numpad and lighting controls).
- **Symbols:** the firmware selects the macOS Latin American or Windows/Linux Latin American symbol map automatically; see the OS notes below.
- **OLEDs:** the left screen shows the layer, modifiers, Caps Lock, WPM and detected OS. The clock, CPU and media widgets appear only while their respective data is fresh; when no host data is fresh, it shows the Velion orb. The right screen shows the animated Velion orb and wordmark.
- **Lighting:** solid Velion cyan on Base, a distinct color per layer, and brightness capped for the controller's safety. The reactive lighting effect is disabled to save flash.

## Typing trainer

![Typing trainer](docs/img/trainer.png)

The trainer has:

- 45 progressive lessons, from the home row to code snippets.
- An on-screen Corne that highlights the next key and any key you need to hold, plus a finger guide.
- Stars, badges, a WPM history and a per-key accuracy heatmap.
- Playback of your attempts, timed tests and a small game.

Everything is derived from `layout.js`, so it follows your changes. Try it at **[corne.velioncorp.com](https://corne.velioncorp.com)** (layer map at [/mapa](https://corne.velioncorp.com/mapa)), or open `trainer/index.html` locally (no build step).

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

## macOS companion

`host/velion_corne_host.py` feeds the left OLED over the VIA raw-HID channel:

- the clock (the keyboard keeps it ticking between updates),
- CPU and RAM usage,
- the current track from Music or Spotify.

It uses under 1 % CPU. Install it as a login agent with:

```sh
bash host/install.sh     # remove with: bash host/uninstall.sh
```

macOS asks for Automation permission the first time it reads Music or Spotify. Browser audio is not detected. See [`host/README.md`](host/README.md).

## OS and keyboard notes

The firmware guesses the host OS during USB enumeration; no companion is needed for shortcuts or symbols. The left OLED shows `MAC`, `WIN` or `LNX`. Until detection resolves, or if QMK is unsure, it uses the macOS map. Detection is a best guess and may fail with some hubs, KVMs or OS versions; reconnecting can help. Select **Latin American** on macOS or Windows, or the `latam` XKB layout on Linux. The trainer and layer diagram still show the macOS shortcut labels.

- **Keyboard type:** macOS must treat the Corne as an **ISO** keyboard, otherwise `<` and `>` cannot be typed. If they come out as `|` and `°`, go to System Settings → Keyboard → "Change Keyboard Type…" and choose ISO.
- **Symbols:** macOS retains the verified ISO map, including `@` = Option+Q, `~` = Option+Ñ, and `\\` = Option+apostrophe. Windows/Linux use AltGr+Q for `@`, AltGr+apostrophe for `\\`, AltGr+plus for `~`, AltGr+left brace for `^`, and AltGr+right brace for grave. The AltGr tilde, circumflex and grave can be dead keys depending on the OS/input-layout variant; press Space afterwards to produce a standalone character. Exact behavior depends on the host layout and has not been hardware-verified on Windows/Linux.
- **Modifiers:** on Windows/Linux the physical Command thumb sends Ctrl and the physical Ctrl key sends GUI/Super. The swap is in RAM only; macOS and unsure use the original modifier positions. The swap applies to standalone Ctrl/GUI keycodes, not modifiers embedded in VIA-assigned mod-tap or modified-key combinations.
- **Navigation/editing:** line start/end use Command+arrows on macOS and Home/End elsewhere; word movement uses Option+arrows on macOS and Ctrl+arrows elsewhere; document start/end use Command+up/down on macOS and Ctrl+Home/End elsewhere. Editing uses Command on macOS and Ctrl elsewhere; redo is Ctrl+Y on Windows and Ctrl+Shift+Z on Linux. Paste plain is Ctrl+Shift+V on Windows/Linux where the application supports it.
- **System:** area/tool screenshots use Win+Shift+S on Windows; full screen uses Print Screen. Linux uses Shift+Print Screen for area and Print Screen for full/tool (desktop behavior varies). Search/Launchpad use the Windows key or Super; Mission Control becomes Win+Tab on Windows and Super on Linux. Emoji uses Win+period on Windows and Ctrl+period on Linux (application/desktop support varies). Lock is Win/Super+L. macOS keeps its original shortcuts.
- **VIA:** the new symbols and shortcuts are firmware custom keycodes. VIA stores numeric keycodes but may not show descriptive names or offer them in its picker; avoid replacing them unless you have a backup. A previously saved VIA dynamic keymap can retain the old mappings after flashing: reset/reload the keymap as described by the flashing workflow, which replaces saved custom mappings.
- **Host widgets:** time, CPU/RAM and media each expire independently after 10 seconds; stopped media is hidden. A time-only sender shows just the clock, without stale CPU or media. CPU/RAM and media still need a companion that supplies them.

## License

The code is under the [MIT License](LICENSE). The Velion name and logo artwork are trademarks of Velion SpA and are not covered by the MIT License (see [LICENSE](LICENSE)).
