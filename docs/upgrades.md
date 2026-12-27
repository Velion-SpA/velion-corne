# Upgrade paths for a Corne rev1

Research notes on what else this keyboard can do: firmware features, displays, controller swaps that keep the same look, and going wireless. Sources are linked inline; verify parts, pinouts and prices before buying, since clones and vendors differ.

## Hardware baseline

From QMK's [`crkbd/rev1/keyboard.json`](https://github.com/qmk/qmk_firmware/blob/master/keyboards/crkbd/rev1/keyboard.json):

- Pro Micro footprint, ATmega32U4 with the Caterina bootloader: 28,672 bytes of application flash, 2.5 KB RAM, 1 KB EEPROM.
- Split serial on **D2**, WS2812 data on **D3** (54 LEDs, 27 per side), matrix rows D4/C6/D7/E6, columns F4/F5/F6/F7/B1/B3.
- 128×32 SSD1306 OLEDs on I²C (D0/D1), mounted over the controller.

This configuration uses about 95 % of the flash, so every new feature on the stock controller has to pay for itself by removing something else.

## 1. More firmware features (QMK)

Cheap to add on the current hardware if the flash allows: combos, tap dance, leader key, Caps Word, key overrides, repeat key, layer lock, OS detection, and dynamic macros. Heavier features (mouse keys, Unicode maps, Vial) compete for the same space. Vial's [firmware size guide](https://get.vial.today/docs/firmware-size.html) is a good reference for what to trim on constrained controllers.

## 2. Displays

**On the current 128×32 OLEDs:** richer pixel art, layer artwork, modifier icons, WPM graphs. With a small companion app on the host, QMK raw HID can push clock, media or system stats to the screen. Flash, not the screen, is the limit.

**Color and higher resolution** need two things the stock board does not have:

1. **A bigger microcontroller.** QMK's [Quantum Painter](https://docs.qmk.fm/quantum_painter) drives `st7735_spi`, `st7789_spi` and `gc9a01_spi` panels with [QGF](https://docs.qmk.fm/quantum_painter_qgf) images. One uncompressed 240×135 RGB565 frame is 64,800 bytes, so this is RP2040 territory.
2. **SPI wiring.** These panels need clock, data, CS, D/C (and often reset and backlight). The four-pin I²C OLED header is not enough, and the spare pins have to be checked against the board and controller.

Measured modules worth considering: [Adafruit 3533](https://www.adafruit.com/product/3533) (0.96" ST7735, 160×80, breakout 32×28×6 mm) and [Adafruit 4383](https://www.adafruit.com/product/4383) (1.14" ST7789, 240×135, breakout 32×27.8×5.7 mm). Both likely need a custom (3D-printed) cover.

[nice!view](https://nicekeyboards.com/docs/nice-view/) is a low-power monochrome memory LCD aimed at wireless builds. It needs an extra CS line ([splitkb FAQ](https://docs.splitkb.com/product-guides/nice-view/frequently-asked-questions)), so it is not a four-pin drop-in.

## 3. Same-size controller upgrades

RP2040 boards in the Pro Micro footprint keep the keyboard looking the same and unlock far more flash and RAM. QMK maps the pins with [`CONVERT_TO`](https://docs.qmk.fm/feature_converters).

| Board | Flash | QMK target | Link |
|---|---:|---|---|
| Elite-Pi | 2 MB | `elite_pi` | [diykeyboards](https://www.diykeyboards.com/parts/product/elite-pi-rp2040-microcontroller) |
| Liatris | 16 MB | `liatris` | [splitkb](https://splitkb.com/collections/all-products/products/liatris) |
| Sea-Picro EXT | 16 MB | `rp2040_ce` | [beekeeb](https://shop.beekeeb.com/products/sea-picro) |
| Frood | 2 MB (typical) | `rp2040_ce` | [kbd.news](https://kbd.news/Frood-RP2040-1706.html) |
| Helios | 16 MB | `helios` | [keebd](https://keebd.com/en-us/products/helios-controller) |
| KB2040 | 8 MB | `kb2040` | [Adafruit](https://www.adafruit.com/product/5302) |

All have 264 KB RAM. Expect roughly USD 10–20 each.

Caveats:

- The current Pro Micros must be desoldered from under the OLEDs. Sockets make future swaps painless; check the height under the OLED.
- RP2040 logic is 3.3 V while the WS2812 LEDs run at 5 V. Many builds work without a level shifter, but it is not guaranteed.

## 4. Wireless

- **Controller:** [nice!nano v2](https://nicekeyboards.com/docs/nice-nano/) (nRF52840) fits the Pro Micro footprint and runs [ZMK](https://zmk.dev). ZMK's `corne` shield supports split over BLE, so the halves talk to each other with no TRRS cable.
- **Live keymap editing:** [ZMK Studio](https://zmk.dev/docs/features/studio) replaces VIA.
- **Dongle:** a [dongle](https://zmk.dev/docs/hardware-integration/dongle) (a third, USB-powered controller acting as central) lets both halves run as peripherals for better battery life.
- **Power:** each half needs a small LiPo and a power switch. RGB is the biggest drain; most wireless Corne builds keep it off or very dim. Estimate runtime with the [ZMK power profiler](https://zmk.dev/power-profiler). Display support in ZMK is still described as [proof of concept](https://zmk.dev/docs/features/displays) beyond the common OLED/nice!view setups.
- **Converting rev1 vs buying a kit:** converting rev1 means wiring battery and switch and dealing with the same 3.3 V LED data issue. A purpose-built wireless Corne kit is simpler.

## 5. Suggested path

1. **Free:** squeeze more out of the current flash (smarter OLED assets, a trimmed font, fewer RGB effects) and redesign the status screen.
2. **About USD 30–40:** swap both controllers for RP2040 boards on sockets. This unlocks Vial, more animations and Quantum Painter.
3. **Later:** color displays with a custom cover, or go wireless with nice!nano + ZMK.
