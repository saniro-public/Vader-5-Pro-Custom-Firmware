#!/usr/bin/env python3
"""
Reproducible patch script for Flydigi Vader 5 Pro Switch/Bluetooth chip (AC6951D4 / si_chip).
Base stock firmware: F5_AC6951D4_For_FG_F500_0082_Ver3.5.1.8.ufw (355,552 bytes)
Output firmware:     SI V3.5.1.8.ufw

Changes from stock:
  1. Switch Wired USB polling upgraded from 125 Hz (8 ms) to 1000 Hz (1 ms):
     - USB endpoint descriptors EP 0x81 IN & EP 0x02 OUT bInterval: 8 ms -> 1 ms.
     - 3-hook JL_TIMER1 (1000 Hz) scheduler cave at 0x01E35700 so Switch Wired
       USB mode posts input reports every 1 ms without affecting other modes.
  2. Switch Pro Bluetooth polling upgraded from 50 Hz (20 ms) to 100 Hz (10 ms):
     - Single-byte patch at dec[0x0A6C9] (os_time_dly(2) -> os_time_dly(1)).
  3. All 8 JieLi UFW / flash / app CRC16 checksums recomputed and verified.
"""
import sys, struct, hashlib

EXPECTED_STOCK_SHA256 = "b9463b4cd73bd364144fb98997816bb52f134b8da03df2115d47f106de910005"
EXPECTED_OUT_SHA256   = "b5b3a18e82888a76f0ea6fbfbd327c0160d204f231a36c81093256e1b3f1eaad"

# 98-byte PI32v2 hook cave at 0x01E35700 (dly_hook, post_hook, timer1_hook)
CAVE_HEX = "50eed80703ff0300010080004021ceeafb60031650eed80703ff03000700c3ff1c730000402152ee300080003016ceea36671004bfeac4a7c3ff1c73000050ee300003ff01000c00402052ee3000c0ffea47e101c1ff0300400082148eea1f670004"

def crc16_jl(data, init=0):
    crc = init
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if (crc & 0x8000) else (crc << 1) & 0xFFFF
    return crc

def jl_crypt(data, key=0xFFFF):
    out = bytearray(len(data))
    for i, b in enumerate(data):
        out[i] = b ^ (key & 0xFF)
        key = ((key << 1) ^ (0x1021 if (key & 0x8000) else 0)) & 0xFFFF
    return bytes(out)

def sfc_crypt(data, root_key=0x5F0F):
    out = bytearray(len(data))
    for off in range(0, len(data), 32):
        k = root_key ^ ((off >> 2) & 0xFFFF)
        out[off:off+32] = jl_crypt(data[off:off+32], k)
    return out

def patch(stock_path, out_path):
    buf = bytearray(open(stock_path, "rb").read())
    sha = hashlib.sha256(buf).hexdigest()
    assert sha == EXPECTED_STOCK_SHA256, f"Stock SHA256 mismatch: {sha}"

    flash = bytearray(buf[0x400 : 0x400 + 0x39000])
    dec = sfc_crypt(flash[0x3000:0x39000], 0x5F0F)

    # 1. Switch Wired USB 1000 Hz (bInterval 8ms -> 1ms + 1000 Hz JL_TIMER1 cave)
    assert dec[0x14F7F] == 0x08 and dec[0x14F86] == 0x08
    dec[0x14F7F] = 0x01
    dec[0x14F86] = 0x01
    dec[0x0A6A4:0x0A6A8] = bytes.fromhex("81ea2c58")  # call dly_hook
    dec[0x0A6AC:0x0A6B0] = bytes.fromhex("81ea2858")  # call dly_hook
    dec[0x0AB2E:0x0AB32] = bytes.fromhex("81eaf055")  # call post_hook
    dec[0x0C9F6:0x0C9FA] = bytes.fromhex("81ea9c46")  # call timer1_hook
    cave = bytes.fromhex(CAVE_HEX)
    dec[0x35700 : 0x35700 + len(cave)] = cave

    # 2. Switch Pro Bluetooth 100 Hz (os_time_dly(2) -> os_time_dly(1))
    assert dec[0x0A6C8:0x0A6CA] == bytes.fromhex("4022")
    dec[0x0A6C9] = 0x21

    # 3. Recompute all JieLi inner & outer CRC16s
    _, _, b_addr, b_len = struct.unpack_from("<HHII", dec, 0x20)
    struct.pack_into("<H", dec, 0x22, crc16_jl(dec[b_addr : b_addr + b_len]))
    struct.pack_into("<H", dec, 0x20, crc16_jl(dec[0x22:0x40]))

    _, _, _, a_len = struct.unpack_from("<HHII", dec, 0x00)
    struct.pack_into("<H", dec, 0x02, crc16_jl(dec[0x20:a_len]))
    struct.pack_into("<H", dec, 0x00, crc16_jl(dec[0x02:0x20]))

    flash[0x3000:0x39000] = sfc_crypt(dec, 0x5F0F)
    buf[0x400 : 0x400 + 0x39000] = flash

    e0 = bytearray(jl_crypt(buf[0x40:0x90], 0xFFFF))
    struct.pack_into("<H", e0, 4, crc16_jl(flash))
    buf[0x40:0x90] = jl_crypt(e0, 0xFFFF)

    h64 = bytearray(jl_crypt(buf[0:0x40], 0xFFFF))
    struct.pack_into("<H", h64, 2, crc16_jl(buf[0x40 : 0x40 + 7 * 0x50]))
    struct.pack_into("<H", h64, 0, crc16_jl(h64[2:64]))
    buf[0:0x40] = jl_crypt(h64, 0xFFFF)

    out_sha = hashlib.sha256(buf).hexdigest()
    assert out_sha == EXPECTED_OUT_SHA256, f"Output SHA256 mismatch: {out_sha}"
    open(out_path, "wb").write(buf)
    print(f"[OK] Built {out_path} ({len(buf):,} B, SHA256={out_sha[:16]}...)")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(f"Usage: {sys.argv[0]} <stock_SI_V3518.ufw> <out_SI_V3.5.1.8.ufw>")
        sys.exit(1)
    patch(sys.argv[1], sys.argv[2])
