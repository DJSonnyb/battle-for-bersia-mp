"""Set the cue volume of an existing troop-voice sound bank made by dwarf_voice.py (same result as rebuilding it with that
tool's VOL), without the processed takes: every sound entry that plays a wave gets the new volume byte, the bank CRC is redone.
  dwarf_voice_vol.py VOLBYTE S_xxx.xsb ...      (USER 2026-12-19: Iddy's dwarf banks 0xA0 -> 0xB4, Thane's level)"""
import struct, sys
sys.path.insert(0, __file__.rsplit('/', 1)[0])
def crc_x25(d):
    c = 0xFFFF
    for b in d:
        c ^= b
        for _ in range(8): c = (c >> 1) ^ 0x8408 if c & 1 else c >> 1
    return c ^ 0xFFFF
vol = int(sys.argv[1], 0)
for p in sys.argv[2:]:
    d = bytearray(open(p, 'rb').read()); assert d[:4] == b'SDBK' and struct.unpack_from('<H', d, 8)[0] == crc_x25(d[18:]), p
    o_sim = struct.unpack_from('<I', d, 34)[0]; ncue = struct.unpack_from('<H', d, 19)[0]
    n = 0
    for i in range(ncue):
        assert d[o_sim + 5 * i] == 4; off = struct.unpack_from('<I', d, o_sim + 5 * i + 1)[0]
        single = d[off] == 0x00; multi = d[off] == 0x01 and d[off + 20] == 0x03      # 0x08 = the silent "event 8" sounds
        if single or multi:
            assert d[off + 1:off + 3] == b'\x07\x00'; d[off + 3] = vol; n += 1
    struct.pack_into('<H', d, 8, crc_x25(d[18:])); open(p, 'wb').write(bytes(d)); print(p, n, 'sounds ->', hex(vol))
