#!/usr/bin/env python3
"""
Reproducible patch script for Flydigi Vader 5 Pro Controller RF/USB chip (TLSR8208).
Base stock firmware: OTA_F5_8208_V1026_1022.bin (23,364 bytes)
Output firmware:     RF V1.0.2.6.bin

Changes from stock:
  1. 3-interface Native HID USB descriptors (XInput interface removed, 1 ms polling).
  2. Wired 1000 Hz Native HID reporting with EP 0x82 command-reply retry stub.
  3. Wireless RF TX boost and keepalive fallback for stable 1000 Hz wireless polling.
  4. Fixed stock non-power-of-2 ring-buffer capacity (12 -> 8) that caused slot
     aliasing deadlocks, and shortened RF duplicate filter window (225 -> 8 ticks)
     for reliable back-to-back handshakes and app switching.
"""
import sys, struct, zlib, hashlib

EXPECTED_STOCK_SHA256 = "5a4beea0f1b25f8ca5a7e2c3b0dfc2f288d471c6567005c49256e613d405b2e9"
EXPECTED_OUT_SHA256   = "c0f60987d32ffe44e8123af8f635498797f4950e9d7afaab0a06dfeebe056ddb"

PATCH_GROUPS = [
    ('Wired 1000 Hz Native HID, command-reply retry stub, & RF TX boost', [
        (0x00030E, "10c0", "c006"),
        (0x0009CE, "0390ed98", "0490fb9f"),
        (0x0009EF, "c1", "80"),
        (0x0033A8, "584a", "3fa0"),
        (0x003414, "e987", "c006"),
        (0x00341E, "e4", "9d"),
        (0x0059C8, "000000000000000000000000000000000000000000000000000000000000", "706504ec0dec050e20ec29ecfe97ea9801a802c001be00aef6c1706d0008"),
    ]),
    ('3-interface Native HID USB descriptors (XInput removed, 1 ms bInterval)', [
        (0x003AE8, "83", "5b"),
        (0x003AF0, "00", "63"),
        (0x003AF4, "01", "00"),
        (0x003AF8, "02", "01"),
        (0x003B30, "00", "63"),
        (0x003B34, "01", "00"),
        (0x003B38, "02", "01"),
        (0x003B42, "73", "4b"),
        (0x003B56, "3a", "12"),
        (0x003B60, "5a", "32"),
        (0x0056E2, "830004", "5b0003"),
        (0x0056EE, "ff5d010011", "0300000009"),
        (0x0056F6, "012581140303030413050803030705810320000107050503200001090401000203000000092110010001222200070582034000020705060340000209040200010301020009211101000122460007058303200002090403000103", "0001222200070582034000010705060340000109040100010301020009211101000122460007058303200001090402000103000000092111010001221f0007058403400001000000000000000000000000000000000000000000"),
        (0x005753, "092111010001221f0007058403400001", "00000000000000000000000000000000"),
        (0x00582C, "01", "00"),
    ]),
    ('Wireless RF ring-buffer cap=12->8 deadlock fix & 8-tick dedup window', [
        (0x0006C4, "e1", "08"),
        (0x005AD0, "0c", "08"),
        (0x005ADC, "0c", "08"),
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
        print(f"Usage: {sys.argv[0]} <stock_8208_V1026.bin> <out_RF_V1.0.2.6.bin>")
        sys.exit(1)
    patch(sys.argv[1], sys.argv[2])
