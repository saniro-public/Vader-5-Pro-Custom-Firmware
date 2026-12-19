#!/usr/bin/env python3
"""
Reproducible patch script for Flydigi Vader 5 Pro USB Dongle (TLSR8208).
Base stock firmware: OTA_F5_Dongle_V0467_1209.bin (22,212 bytes)
Output firmware:     Dongle V0.4.6.7.bin

Changes from stock:
  1. 3-interface Native HID USB descriptors (XInput interface removed, 1 ms polling).
  2. Extra Native HID TX service hook for consistent 1000 Hz wireless reporting
     without masking interrupts (OTA endpoint 0x84 untouched).
  3. Fixed stock non-power-of-2 ring-buffer capacity (12 -> 8) on both command
     queues to prevent permanent wireless command deadlocks, and shortened the
     reply dedup window (225 -> 8 ticks) for clean app switching.
"""
import sys, struct, zlib, hashlib

EXPECTED_STOCK_SHA256 = "c2f07c30f02bb844fc76bfd64abda985cfec2e340920a2cc7dc04d4a5dcc3c3a"
EXPECTED_OUT_SHA256   = "bce47021a51a132ad7f3e77b55132074554215e98887c499d9c113c8fc042e7f"

PATCH_GROUPS = [
    ('Extra Native HID USB service stub & XInput TX bypass (no IRQ mask)', [
        (0x000750, "106503ec", "01a07007"),
        (0x0009EA, "0b4800abe8c0", "00a30b40e887"),
        (0x000B42, "ff97d19d", "0090f79f"),
        (0x001B34, "000000000000000000000000000000000000", "2540fe97d79d00a801c101a22240fe97519f"),
        (0x001B49, "0000000000000000000000000000000000000000000000000000000000000000000000000000", "6501909d9b060b1b4800ab06c0050b1b4801a2130201c1fe97249f006dc006c22c8400220180"),
        (0x003456, "ff97179f", "fe97779b"),
    ]),
    ('3-interface Native HID USB descriptors (XInput removed, 1 ms bInterval)', [
        (0x003590, "83", "5b"),
        (0x003598, "00", "63"),
        (0x00359C, "01", "00"),
        (0x0035A0, "02", "01"),
        (0x0035D8, "00", "63"),
        (0x0035DC, "01", "00"),
        (0x0035E0, "02", "01"),
        (0x0035EA, "73", "4b"),
        (0x0035FE, "3a", "12"),
        (0x003608, "5a", "32"),
        (0x0052EE, "830004", "5b0003"),
        (0x0052FA, "ff5d010011", "0300000009"),
        (0x005302, "012581140303030413050803030705810320000107050503200001090401000203000000092110010001222200070582034000020705060340000209040200010301020009211101000122460007058303200002090403000103", "0001222200070582034000010705060340000109040100010301020009211101000122460007058303200001090402000103000000092111010001221f0007058403400001000000000000000000000000000000000000000000"),
        (0x00535F, "092111010001221f0007058403400001", "00000000000000000000000000000000"),
        (0x005438, "01", "00"),
    ]),
    ('Wireless RF ring-buffer cap=12->8 deadlock fix & 8-tick dedup window', [
        (0x0008B0, "e1", "08"),
        (0x005650, "0c", "08"),
        (0x005660, "0c", "08"),
    ]),
]

def telink_crc32(data):
    return (~zlib.crc32(data)) & 0xFFFFFFFF

def patch(stock_path, out_path):
    data = bytearray(open(stock_path, "rb").read())
    sha = hashlib.sha256(data).hexdigest()
    assert sha == EXPECTED_STOCK_SHA256, f"Stock SHA256 mismatch: {sha}"
    for title, patches in PATCH_GROUPS:
        for off, orig_hex, new_hex in patches:
            orig = bytes.fromhex(orig_hex)
            new = bytes.fromhex(new_hex)
            assert data[off:off+len(orig)] == orig, f"Mismatch at 0x{off:06X} ({title})"
            data[off:off+len(new)] = new
    crc = telink_crc32(data[:-4])
    struct.pack_into("<I", data, len(data) - 4, crc)
    out_sha = hashlib.sha256(data).hexdigest()
    assert out_sha == EXPECTED_OUT_SHA256, f"Output SHA256 mismatch: {out_sha}"
    open(out_path, "wb").write(data)
    print(f"[OK] Built {out_path} ({len(data):,} B, CRC32=0x{crc:08X}, SHA256={out_sha[:16]}...)")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(f"Usage: {sys.argv[0]} <stock_Dongle_V0467.bin> <out_Dongle_V0.4.6.7.bin>")
        sys.exit(1)
    patch(sys.argv[1], sys.argv[2])
