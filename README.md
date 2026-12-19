# Flydigi Vader 5 Pro — Custom Firmware

Custom firmware patches for all four chips of the **Flydigi Vader 5 Pro (Architecture 4.0)** — Main Controller (`MH2113`), Controller RF/USB (`TLSR8208`), Wireless USB Dongle (`TLSR8208`), and Switch/Bluetooth (`AC6951D4`) — focused on **1000 Hz Native HID polling**, **lower input latency**, **broader third-party software compatibility**, and **reliable switching between applications** on both wired and wireless connections.

## Firmware Summary

| Chip | Patch Script | Stock Base | Output File | Key Improvements Over Stock |
| :--- | :--- | :--- | :--- | :--- |
| **Main Controller (`MH2113`)** | [`Source/patch_gamepad_mh2113.py`](Source/patch_gamepad_mh2113.py) | `V7.1.5.4` | `Gamepad V7.1.5.4.bin` | Faster IMU SPI reads and linear gyro deadband tuning; Native HID priority with always-on third-party access; cleaner acquire/release handshaking and quiet window when switching apps; Deep Navy Blue (`#001E5A`) default LED profile. |
| **Controller RF / USB (`TLSR8208`)** | [`Source/patch_rf_8208.py`](Source/patch_rf_8208.py) | `V1.0.2.6` | `RF V1.0.2.6.bin` | 3-interface Native HID USB layout at 1000 Hz (`1 ms` polling, XInput removed); wired command-reply retry fix; wireless RF TX boost and keepalive fallback; fixed stock ring-buffer aliasing deadlock (`cap 12 -> 8`) and shortened duplicate-packet filter (`225 -> 8` ticks) for reliable handshakes. |
| **USB Dongle (`TLSR8208`)** | [`Source/patch_dongle_8208.py`](Source/patch_dongle_8208.py) | `V0.4.6.7` | `Dongle V0.4.6.7.bin` | 3-interface Native HID USB layout at 1000 Hz (`1 ms` polling, XInput removed); extra Native HID USB service path without masking interrupts; fixed stock ring-buffer aliasing deadlock (`cap 12 -> 8`) and shortened reply dedup window (`225 -> 8` ticks) so switching apps no longer stalls wireless commands. |
| **Switch / Bluetooth (`AC6951D4`)** | [`Source/patch_si_ac6951d4.py`](Source/patch_si_ac6951d4.py) | `V3.5.1.8` | `SI V3.5.1.8.ufw` | Switch Wired USB polling upgraded from 125 Hz (`8 ms`) to **1000 Hz** (`1 ms`); Switch Pro Bluetooth polling upgraded from 50 Hz (`20 ms`) to **100 Hz** (`10 ms`). |

## What Improved From Stock

- **True 1000 Hz Native HID (Wired & Wireless):** Removes the stock XInput interface priority so the controller enumerates cleanly as a 1000 Hz Native HID device over both USB and the 2.4 GHz wireless dongle, improving compatibility with third-party native HID input drivers and remapping software.
- **Lower Latency & Cleaner Motion Response:** Combines and optimizes IMU SPI reads on the main controller for lower motion latency and applies linear gyro deadband tuning, paired with an RF TX boost and extra USB service pass on the wireless path.
- **Reliable App Switching (Wired & Wireless):** Fixes three stock firmware issues that previously caused controllers to hang or stop responding when switching between applications:
  1. Proper Native HID stream start/stop and handshake quiet-window handling on `MH2113` (no app-name lock or unexpected timeout drops).
  2. Fixed a stock ring-buffer bug in both `TLSR8208` RF firmwares (non-power-of-2 queue capacity `12` masked with `& 11`) that permanently deadlocked wireless host-to-controller commands whenever 5+ commands queued up.
  3. Shortened the stock RF duplicate-packet filter from ~350–700 ms (`225` ticks) to ~12–25 ms (`8` ticks) so rapid back-to-back handshakes are never dropped while still filtering RF retransmits.
- **Faster Switch Wired & Bluetooth Polling:** Upgrades Switch Wired USB from 125 Hz to 1000 Hz and Switch Pro Bluetooth from 50 Hz to 100 Hz while keeping all other modes untouched.
- **Default LED Color:** Sets the default onboard profile LED strip to Deep Navy Blue (`#001E5A`). Hold `SELECT + START + FN` for ~5 seconds after flashing to reload default onboard profiles if needed.

## Reproducible Patch Source Code

Every custom firmware is generated directly from its official stock binary using the standalone Python 3 scripts in [`Source/`](Source/):

- [`Source/patch_gamepad_mh2113.py`](Source/patch_gamepad_mh2113.py) — patches stock `F5_Gamepad_MH2113_V7154_DFU_20260612.bin`
- [`Source/patch_rf_8208.py`](Source/patch_rf_8208.py) — patches stock `OTA_F5_8208_V1026_1022.bin`
- [`Source/patch_dongle_8208.py`](Source/patch_dongle_8208.py) — patches stock `OTA_F5_Dongle_V0467_1209.bin`
- [`Source/patch_si_ac6951d4.py`](Source/patch_si_ac6951d4.py) — patches stock `F5_AC6951D4_For_FG_F500_0082_Ver3.5.1.8.ufw`
- [`Source/build_all.py`](Source/build_all.py) — builds and SHA-256 verifies all four firmwares in one step

### How to Rebuild From Stock

Place the four official stock firmware binaries in a `Stock/` folder and run:

```bash
python3 Source/build_all.py ./Stock ./Firmwares
```

Each script verifies the input stock SHA-256, applies the exact documented patches, recomputes all required checksums (Telink CRC32 / JieLi CRC16), and verifies the output SHA-256 byte-for-byte.

## Expected Output Checksums (SHA-256)

| Output File | Size | SHA-256 |
| :--- | ---: | :--- |
| `Gamepad V7.1.5.4.bin` | 114,188 B | `cedbab644bcbd0cde782c5baf4bd5410e0733c901d63beade68370f259a0f8f8` |
| `RF V1.0.2.6.bin` | 23,364 B | `c0f60987d32ffe44e8123af8f635498797f4950e9d7afaab0a06dfeebe056ddb` |
| `Dongle V0.4.6.7.bin` | 22,212 B | `bce47021a51a132ad7f3e77b55132074554215e98887c499d9c113c8fc042e7f` |
| `SI V3.5.1.8.ufw` | 355,552 B | `b5b3a18e82888a76f0ea6fbfbd327c0160d204f231a36c81093256e1b3f1eaad` |
