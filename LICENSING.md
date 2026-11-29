# Licensing

Obscura Line is built on Mechanica Obscura and Dinghy and, like them, is free software under the GNU General Public License, version 3 only (`GPL-3.0-only`, full text in
`LICENSE`). You may use, study, change and share it. If you give someone a firmware built from it, give them its
complete source under the same licence too.

## Who made what

| | |
| --- | --- |
| The platform: `firmware/hal/`, `firmware/loader/`, `crt0.S`, `app.ld`, `firmware/src/` (`usb.c`, `ota.c`, `recovery.c`, `lcd.c`, `gfx.c`, `libc.c`, `bootguard.h`, `uac_fir.h`), `tools/` | Copyright (C) 2026 Leo Kuroshita (@kurogedelic), Hügelton Instruments ([Felucca](https://github.com/hugelton/Felucca)), with the changes of [SLOOP](https://github.com/isod89/sloop-fm1) (isod89) |
| The SMK-37 board layer: `firmware/hal/smk_input.h`, `fm1_flash_map.h`, the SMK-37 parts of `fm1_cc.h`, `fm1_flash.h`, `fm1_lcd_hw.h`, `lcd.c`, `ota.c`, `bootguard.h`, `firmware/loader/`, `tools/fm1pkg_make.py`, `tools/fm1_install.py`, `tools/build.py`; `firmware/src/smk_wheel.h`; `tests/ota_test.c`, `ldr_test.c`, `install_test.py`, `smk_wheel_test.c`, `smk_pkg_test.py` | Copyright (C) 2026 M. Geisler (genkigenki/makkuro), from [genkigenki/sloop-fm1](https://github.com/genkigenki/sloop-fm1) branch `smk37` (the reference port of the [fm1-to-smk37](https://github.com/genkigenki/fm1-to-smk37) kit) |
| The TRS MIDI IN `firmware/src/midi_uart.c` | Felucca's, as sloopDX carries it, with the ring read by content from Felucca [Salt] 0.9-salt14 by ChanceTheMaker (found by keremimo) |
| The update loader's screen: `firmware/loader/ldr_screen.c`, `tests/ldr_screen_test.c` | Copyright (C) 2026 zvenson (from OberVave, the Firmware Hub's look); the idea, a loader that draws, its 5 x 7 letters and the order of things from [Skiff](https://github.com/illuminus5/skiff) by illuminus5, GPL-3.0 |
| From OberVave: the storage (blobs, slots), `LCD_IDLE`, the SMK-37 wiring of `platform.c`, `store.h`, the pad event queue in `smk_input.h`, `tests/smk_flash_test.c`, `tests/run_tests.sh`, the CI workflow | Copyright (C) 2026 zvenson |
| The wiring `platform.c`, the host mode `tests/host.c` | zvenson ([Dinghy](https://github.com/zvenson/dinghy)) |
| The game Obscura Line is built on: `mo_*.c`, the puzzles `g_*.c` (but `g_travel.c`), `tools/gen_mo_tables.py`, `firmware/gen/mo_tables.h`, `tests/walkthrough.py`, `tools/content.py`, `tools/style/`; its puzzle designs | the Mechanica Obscura authors, GPL-3.0-only |
| Obscura Line: `firmware/src/obscura.c`, `g_travel.c` (the train engine from DENSHA FM1), `g_rhythm.c`, `content/`, the lines and travel parts of `tools/content.py`, its story, music and art (all drawn in code) | MammothCheese (Eastlake Games), 2026, GPL-3.0-only |
| The browser version: `emu/web.c`, `emu/build.sh`, `emu/build.ps1`, `docs/play.html`, `docs/play_ja.html`, `docs/play/emu.js` | MammothCheese, after Somewhere Else's play page and the Clavioline's `emu/web.c`, GPL-3.0-only |
| The Japanese edition: `tools/ja/` (the translation, `apply_ja.py`, the kana cipher `g_cipher_kana.c`, after Mechanica Obscura's `g_cipher.c`), `tools/text_export.py`, `docs/guide_ja.html` | MammothCheese (Eastlake Games), 2026, GPL-3.0-only |

## Third-party material

| What | Licence | Where |
| --- | --- | --- |
| Terminus font 8x16 (ter-u16n), rendered into `firmware/gen/felucca_font.h` | SIL OFL 1.1 | `assets/fonts/Terminus-LICENSE.txt` |
| GNU Unifont JP 16.0.04 (`tools/ja/fonts/unifont_jp.otf`), the 16 px Japanese glyphs, rendered into `firmware/gen/ja_font.h` for the Japanese edition | SIL OFL 1.1 (or GPL-2.0-or-later with the font embedding exception) | `tools/ja/fonts/Unifont-JP-LICENSE.txt` |
| PixelMplus 12 (`tools/ja/fonts/PixelMplus12-Regular.ttf`), the 24 px Japanese glyphs, likewise | M+ FONT LICENSE (free use, copy and distribution) | `tools/ja/fonts/PixelMplus_LICENSE.txt` |
| JieLi AC79 SDK: `uboot.boot`, `cfg_tool.bin`, `eq_cfg_hw.bin` are read from your SDK checkout at build time and placed in the package; no SDK files are in this tree | Apache-2.0 | <https://gitee.com/Jieli-Tech/fw-AC79_AIoT_SDK> |

## The logo

Dinghy's designburg signet is not part of this tree (it is not under the GPL and marks Dinghy itself).

## Trademarks

"Felucca" and "Hügelton Instruments" are names of Hügelton Instruments; "M-VAVE", "FM-1", "SMK-37" and "MKE-P37"
belong to their owners. Neither Dinghy nor Obscura Line is made or endorsed by them.
