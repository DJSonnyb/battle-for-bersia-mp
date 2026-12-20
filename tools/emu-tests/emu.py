import struct, math, random, sys
from unicorn import *
from unicorn.x86_const import *
import pefile
EXE=__import__('os').environ.get('KUF_EMU_EXE', '/home/claude/battle-for-bersia-mp/dist/Heroes_MP_v1.5.1.exe')
DLL='/tmp/dxdl/x86/d3dx9_43.dll'
mu=Uc(UC_ARCH_X86, UC_MODE_32)
def mapimg(path, base_override=None):
    pe=pefile.PE(path); img=pe.get_memory_mapped_image(); base=pe.OPTIONAL_HEADER.ImageBase
    size=(len(img)+0xFFFF)&~0xFFFF
    mu.mem_map(base, size); mu.mem_write(base, img)
    return pe, base
pe_exe,_=mapimg(EXE)
import os
# The D3DX9 DLL is only needed by the tests that call D3DX maths (t1-t5, t11-t13); the others run without it.
pe_dll = mapimg(DLL)[0] if os.path.exists(DLL) else None
if pe_dll is None: print('note: %s not found - tests that call D3DX functions will fail' % DLL)
STK=0x00100000; mu.mem_map(STK, 0x100000)
HEAP=0x30000000; mu.mem_map(HEAP, 0x100000)
RET=0x2FFF0000; mu.mem_map(RET, 0x1000); mu.mem_write(RET, b'\xf4')   # hlt
# x87 control word 027F, mxcsr 1F80 (as the game sets them)
INIT=0x2FFE0000; mu.mem_map(INIT, 0x1000)
mu.mem_write(INIT, b'\x9b\xdb\xe3' + b'\xd9\x2d' + struct.pack('<I', INIT+0x100) + b'\x0f\xae\x15' + struct.pack('<I', INIT+0x104) + b'\xf4')
mu.mem_write(INIT+0x100, struct.pack('<HxxI', 0x027F, 0x1F80))
mu.reg_write(UC_X86_REG_ESP, STK+0x80000)
mu.emu_start(INIT, INIT+0x100)
def w32(a,v): mu.mem_write(a, struct.pack('<I', v & 0xFFFFFFFF))
def r32(a): return struct.unpack('<I', mu.mem_read(a,4))[0]
def call(fn, args, ecx=None):
    sp=STK+0x80000
    for a in reversed(args): sp-=4; w32(sp, a)
    sp-=4; w32(sp, RET)
    mu.reg_write(UC_X86_REG_ESP, sp)
    for r,v in ((UC_X86_REG_EBX,0x11111111),(UC_X86_REG_ESI,0x22222222),(UC_X86_REG_EDI,0x33333333),(UC_X86_REG_EBP,0x44444444)): mu.reg_write(r,v)
    if ecx is not None: mu.reg_write(UC_X86_REG_ECX, ecx)
    mu.emu_start(fn, RET, count=2000000)
    pops = mu.reg_read(UC_X86_REG_ESP) - (sp+4)
    saved = all(mu.reg_read(r)==v for r,v in ((UC_X86_REG_EBX,0x11111111),(UC_X86_REG_ESI,0x22222222),(UC_X86_REG_EDI,0x33333333),(UC_X86_REG_EBP,0x44444444)))
    return mu.reg_read(UC_X86_REG_EAX), pops, saved
def wf(a, fl): mu.mem_write(a, struct.pack('<%df'%len(fl), *fl))
def rf(a, n): return list(struct.unpack('<%df'%n, mu.mem_read(a, 4*n)))
