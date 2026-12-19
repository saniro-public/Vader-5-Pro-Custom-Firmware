#!/usr/bin/env python3
"""
Build all 4 Flydigi Vader 5 Pro custom firmwares from their stock binaries.
Place the 4 stock firmware files in a folder (e.g. ./Stock) and run:
    python3 Source/build_all.py ./Stock ./Firmwares
"""
import os, sys
from patch_gamepad_mh2113 import patch as patch_gamepad
from patch_rf_8208 import patch as patch_rf
from patch_dongle_8208 import patch as patch_dongle
from patch_si_ac6951d4 import patch as patch_si

TARGETS = [
    ("Gamepad", "F5_Gamepad_MH2113_V7154_DFU_20260612.bin",          "Gamepad V7.1.5.4.bin", patch_gamepad),
    ("RF",      "OTA_F5_8208_V1026_1022.bin",                        "RF V1.0.2.6.bin",      patch_rf),
    ("Dongle",  "OTA_F5_Dongle_V0467_1209.bin",                      "Dongle V0.4.6.7.bin",  patch_dongle),
    ("SI",      "F5_AC6951D4_For_FG_F500_0082_Ver3.5.1.8.ufw",       "SI V3.5.1.8.ufw",      patch_si),
]

def main():
    if len(sys.argv) != 3:
        print(f"Usage: {sys.argv[0]} <stock_dir> <out_dir>")
        sys.exit(1)
    stock_dir, out_dir = sys.argv[1], sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    for label, src_name, dst_name, fn in TARGETS:
        src = os.path.join(stock_dir, src_name)
        dst = os.path.join(out_dir, dst_name)
        if not os.path.exists(src):
            print(f"[SKIP] {label}: missing stock file {src}")
            continue
        fn(src, dst)

if __name__ == "__main__":
    main()
