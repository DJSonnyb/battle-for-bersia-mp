"""Read 'Crusader Resource File Ver 0.1' packs (data1..5.dat) - layout from Dr.dray's codex (strident-mesh.md section 3)."""
import struct
class Pack:
    def __init__(self, path):
        self.f = open(path, 'rb'); self.f.seek(0, 2); n = self.f.tell()
        self.f.seek(n - 4); do = struct.unpack('<I', self.f.read(4))[0]
        self.f.seek(do); h = self.f.read(0x40); nf = struct.unpack_from('<I', h, 0x24)[0]
        self.e = {}
        for _ in range(nf):
            cnt = struct.unpack('<I', self.f.read(4))[0]; folder = self.f.read(260).split(b'\0')[0].decode('latin1').lower()
            for _ in range(cnt):
                r = self.f.read(40); name = r[:32].split(b'\0')[0].decode('latin1')
                off, sz = struct.unpack_from('<II', r, 32); self.e[(folder + name).lower()] = (off, sz, folder + name)
    def find(self, name, folder='data\\units\\'):
        return self.e.get((folder + name).lower())
    def read(self, name, folder='data\\units\\'):
        k = self.find(name, folder)
        if not k: return None
        self.f.seek(k[0]); return self.f.read(k[1])
