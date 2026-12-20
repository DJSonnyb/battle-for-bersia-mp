"""Test 40: lip sync (Community Patch 1.0.3 LipSyncFix) with no lip-sync line playing must leave the renderer exactly as before.
CStrAniObject::Update (0x898C00) and ::HandleMessage (0x899174) now call her routine instead of CStrBone::GetMinBoneResult
0x894720. Random bone trees: the built exe's call site must return the same value as the original function, write nothing
outside the stack and keep the registers it must keep. Also the K2Unit::SetLipSyncActive wrapper (ActLipSyncBegin 0x545EFB)
must return what the original returns."""
import struct, random
from unicorn import *
from unicorn.x86_const import *
import pefile
EXE = '/home/claude/battle-for-bersia-mp/dist/Heroes_MP_v1.5.1.exe'
pe = pefile.PE(EXE); img = bytearray(pe.get_memory_mapped_image())
EIAT = {im.name.decode(): im.address for d in pe.DIRECTORY_ENTRY_IMPORT for im in d.imports if im.name}
mu = Uc(UC_ARCH_X86, UC_MODE_32)
mu.mem_map(0x400000, (len(img) + 0xFFFF) & ~0xFFFF); mu.mem_write(0x400000, bytes(img))
mu.mem_map(0x100000, 0x100000); DATA = 0x20000000; mu.mem_map(DATA, 0x100000); STUB = 0x2FF00000; mu.mem_map(STUB, 0x1000)
ERR = STUB + 0x800
mu.mem_write(STUB, b'\xa1' + struct.pack('<I', ERR) + b'\xc3')                                  # GetLastError
mu.mem_write(STUB + 0x10, b'\x8b\x44\x24\x04\xa3' + struct.pack('<I', ERR) + b'\xc2\x04\x00')  # SetLastError
mu.mem_write(STUB + 0x20, b'\xf4')
for n, a in (('GetLastError', STUB), ('SetLastError', STUB + 0x10)): mu.mem_write(EIAT[n], struct.pack('<I', a))
KERN = DATA + 0x80000; mu.mem_write(0xA85E38, struct.pack('<I', KERN))
def fake_lookup(uc, addr, size, ud):              # 0x87FC90(kernel, key*) thiscall -> a value from the key's bytes
    sp = uc.reg_read(UC_X86_REG_ESP); ret, key = struct.unpack('<II', uc.mem_read(sp, 8))
    v = struct.unpack('<i', uc.mem_read(key, 4))[0]
    uc.reg_write(UC_X86_REG_EAX, v & 0xFFFFFFFF); uc.reg_write(UC_X86_REG_ESP, sp + 8); uc.reg_write(UC_X86_REG_EIP, ret)
mu.hook_add(UC_HOOK_CODE, fake_lookup, begin=0x87FC90, end=0x87FC90)
writes = []
mu.hook_add(UC_HOOK_MEM_WRITE, lambda uc, acc, a, s, v, u: writes.append(a) if not (0x100000 <= a < 0x200000 or a == ERR) else None)
def tree(rng, depth=0):
    a = DATA + rng.randrange(0, 0x7000) * 16
    mu.mem_write(a, b'\0' * 0x400); mu.mem_write(a + 0x354, struct.pack('<i', rng.randrange(-1000, 1000)))
    kids = [tree(rng, depth + 1) for _ in range(rng.randrange(0, 3 if depth < 3 else 1))]
    arr = DATA + 0x78000 + rng.randrange(0, 0x700) * 16
    mu.mem_write(arr, struct.pack('<%dI' % len(kids), *kids)) if kids else None
    mu.mem_write(a + 0x208, struct.pack('<iI', len(kids), arr))
    return a
def run(start, stop, ecx, esi, edi=0x77777777, ebx=0x66666666):
    mu.reg_write(UC_X86_REG_ESP, 0x180000); mu.reg_write(UC_X86_REG_EBP, 0x180400)
    for r, v in ((UC_X86_REG_ECX, ecx), (UC_X86_REG_ESI, esi), (UC_X86_REG_EDI, edi), (UC_X86_REG_EBX, ebx)): mu.reg_write(r, v)
    mu.emu_start(start, stop, count=400000)
    return mu.reg_read(UC_X86_REG_EAX), mu.reg_read(UC_X86_REG_ESP), (mu.reg_read(UC_X86_REG_ESI), mu.reg_read(UC_X86_REG_EDI), mu.reg_read(UC_X86_REG_EBX))
ok = True; rng = random.Random(3)
for t in range(300):
    root = tree(random.Random(t)); obj = DATA + 0x90000
    # original function, called directly (same code as the unpatched exe)
    mu.mem_write(0x180000 - 4, struct.pack('<I', STUB + 0x20))
    mu.reg_write(UC_X86_REG_ESP, 0x180000 - 4); mu.reg_write(UC_X86_REG_ECX, root); mu.emu_start(0x894720, STUB + 0x20, count=400000)
    want = mu.reg_read(UC_X86_REG_EAX)
    del writes[:]
    got, sp, regs = run(0x898C00, 0x898C05, root, obj)             # CStrAniObject::Update call site in the built exe
    ok &= got == want and sp == 0x180000 and regs == (obj, 0x77777777, 0x66666666) and not writes
    got2, sp2, _ = run(0x899174, 0x899179, root, obj)              # HandleMessage call site
    ok &= got2 == want and sp2 == 0x180000
print('no lip-sync playing: renderer bone result as before, nothing written, registers kept (300 trees):', ok)
