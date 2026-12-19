#!/usr/bin/env python3
"""
Reproducible patch script for Flydigi Vader 5 Pro Main Controller (MH2113).
Base stock firmware: F5_Gamepad_MH2113_V7154_DFU_20260612.bin (114,188 bytes)
Output firmware:     Gamepad V7.1.5.4.bin

Changes from stock:
  1. Combined/fast-path IMU SPI reads and linear gyro deadband tuning for lower
     input latency and cleaner motion response.
  2. Native HID priority (XInput disabled), always-on third-party HID access,
     and clean 0x1C acquire/release + handshake quiet window for reliable
     switching between applications without locking or stalling.
  3. Default onboard LED strip color updated to Deep Navy Blue (#001E5A).
"""
import sys, hashlib

EXPECTED_STOCK_SHA256 = "3b81a4ad188da14afd97384dae24f5bbd1e1434468a850ec5555eaf1fa3c637d"
EXPECTED_OUT_SHA256   = "cedbab644bcbd0cde782c5baf4bd5410e0733c901d63beade68370f259a0f8f8"

PATCH_GROUPS = [
    ('IMU fast-path SPI read & linear gyro deadband tuning', [
        (0x00121A, "89", "49"),
        (0x00121E, "810119b9", "410100bf"),
        (0x00488E, "af4aa2f10c01881d0ff075f90020aa4981f83501", "0020ad4981f83501ad4aa2f10c01881d0ff071f9"),
        (0x004DCA, "32", "05"),
        (0x01392A, "757f", "426f"),
        (0x013968, "7a7f", "486f"),
        (0x013976, "14", "60"),
        (0x01398A, "14", "60"),
        (0x013AC3, "48008829492c39898d401a", "49294c0022885aa65a801b"),
        (0x013AD0, "28802048418825482c38c08d081a00b268801c48818821482c38008e081a00b2a880", "c6177040801b093800d500207040801ba8520232062aefd303e000bf00bf00bf00bf"),
        (0x013FA4, "8a", "8c"),
        (0x013FB8, "ca", "cc"),
        (0x0140C0, "01220b21fff71afe00269df8000000f00300032801d1012000e000208046b8f1000f4bd001ab0c2211460020fff706fe", "03330d220b21fff719fe00269df8030000f00300032801d1012000e000208046b8f1000f4ad003e000bf00bf00bf00bf"),
        (0x0141AA, "02", "00"),
        (0x0144CA, "8a", "8c"),
        (0x0144DE, "ca", "cc"),
        (0x0145F4, "01220b21fff79cfe00269df8000000f00300032801d1012000e000208046b8f1000f4bd001ab0c2211460020fff788fe", "03330d220b21fff79bfe00269df8030000f00300032801d1012000e000208046b8f1000f4ad003e000bf00bf00bf00bf"),
        (0x0146DE, "02", "00"),
        (0x014F6C, "f9f738f800bf02214a482438f9f785f80028f8d0", "818101898907fcd50189c907fcd5808960550ce0"),
        (0x014F82, "012146482438f9f77df80028f8d043482438f9f726f86055", "00bf00bf00bf00bf00bf00bf00bf00bf00bf00bf00bf00bf"),
        (0x014FBC, "f9f710f800bf022136482438f9f75df80028f8d0", "818101898907fcd50189c907fcd5808960550ce0"),
        (0x014FD2, "012132482438f9f755f80028f8d02f482438f8f7feff6055", "00bf00bf00bf00bf00bf00bf00bf00bf00bf00bf00bf00bf"),
    ]),
    ('Native HID mode priority (XInput disabled) & clean app-switching handshake', [
        (0x004A20, "fff79afe", "01f0e2ff"),
        (0x004A2D, "78", "20"),
        (0x004A63, "78", "20"),
        (0x0066BF, "78", "20"),
        (0x0066C4, "4078", "0120"),
        (0x0066D6, "0078", "0120"),
        (0x006714, "2079", "26e0"),
        (0x0067A7, "78", "20"),
        (0x0067AC, "4078", "0120"),
        (0x0069D8, "0078", "0120"),
        (0x0069DE, "fff783fe60b9012d", "012d30d821e000bf"),
        (0x0069E8, "1422611db64812f097f80020b549087001204870012695b91422611db04812f0e1f858b914220021ad4812f0c9f80120ac49087000204870012600e00026012d0cd1fff75dfe28b11422611da448", "10b5fdf7b5fe0c4980b10c4a9278072a09d01c2a01d1002306e0102a03d0012a03d10b780bb1fa230b7010bd0b7813b15b1e0b70012010bd9301002098750020a8494d70a84900200880012606e0"),
    ]),
    ('Default onboard Profile LED color table (Deep Navy Blue #001E5A)', [
        (0x018FF0, "ff1e00ff1e00ff1e00ff1e00ff1e00ff1e00ff1e00ff1e00ff1e00ff1e", "00ff0000ff0000ff0000ff0000ff0000ff0000ff0000ff0000ff0000ff"),
        (0x019131, "363cff363cff363cff363cff363cff363cff363cff363cff363cff363c", "0000ff0000ff0000ff0000ff0000ff0000ff0000ff0000ff0000ff0000"),
        (0x019260, "090414", "000c64"),
        (0x019270, "9f0060b60049d4002bff0000d42a00b649009f60008e7100808000718e0071008e8000808e00719f0060b60049d4002bff", "001e5a001e5a001e5a001e5a001e5a001e5a001e5a001e5a001e5a001e5a00000000000000000000000000000000000000"),
        (0x0192A3, "d42a00b649009f60002a00d54900b660009f71008e8000808e00719f0060b60049d4002bff", "00000000000000000000000000000000000000000000000000000000000000000000000000"),
        (0x0192CB, "49b6002bd4", "0000000000"),
        (0x0192D2, "ff2a00d54900b660009f71008e8000808e00719f006000808000718e00609f0049b6002bd4", "00000000000000000000000000000000000000000000000000000000000000000000000000"),
        (0x0192F9, "ff2a00d54900b660009f71008e00b649009f60008e7100808000718e00609f0049b6002bd4", "00000000000000000000000000000000000000000000000000000000000000000000000000"),
        (0x019320, "ff2a00d52bd4", "000000000000"),
        (0x019328, "ff", "00"),
        (0x01932B, "d52a00b649009f60008e7100808000718e00609f0049b6718e00609f0049b6002bd4", "00000000000000000000000000000000000000000000000000000000000000000000"),
        (0x01934F, "ff", "00"),
        (0x019352, "d52a00b649009f60008e710080809f60008e7100808000718e00609f0049b6002bd4", "00000000000000000000000000000000000000000000000000000000000000000000"),
        (0x019376, "ff", "00"),
        (0x019379, "d52a00b649ff", "000000000000"),
        (0x019381, "d42a00b649009f60008e7100808000718e00609f0049b6002bd4", "0000000000000000000000000000000000000000000000000000"),
    ]),
]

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
    out_sha = hashlib.sha256(data).hexdigest()
    assert out_sha == EXPECTED_OUT_SHA256, f"Output SHA256 mismatch: {out_sha}"
    open(out_path, "wb").write(data)
    print(f"[OK] Built {out_path} ({len(data):,} B, SHA256={out_sha[:16]}...)")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(f"Usage: {sys.argv[0]} <stock_MH2113_V7154.bin> <out_Gamepad_V7.1.5.4.bin>")
        sys.exit(1)
    patch(sys.argv[1], sys.argv[2])
