SECTIONS {
  . = 0xAF1000;
  .text : { *(.text.net_*) *(.text*) }
  /* v95: constants and initialised data live in section .kjb (0xB16000), zero data at 0xB1A000 - the .kuf net area
     (0xAF1000-0xB00000, Keaton's fixes from 0xB00000) only holds code now */
  .rodata 0xB16000 : { *(.rodata) *(.rodata.cst*) }
  .data : { *(.data*) }
  .bss 0xB1A000 (NOLOAD) : { *(.bss*) *(COMMON) }
  /* v99: overflow code (load-time / rare functions) in .kjb at 0xB1C000 - section .kjb is executable */
  .ktext 0xB1C000 : { *(.ktext*) }   /* TEST23: strings were here; Test 59 merge (2026-12-18): strings moved to .kt2 (.kjb full with Co-op Story) */
  /* USER 2026-12-16 (Thane / the elf looks: "add space in the exe for new stuff"): section .kt2 at 0xB7B000 (after Keaton's .kf3),
     0x40000 bytes of further code and data - KT2 / KT2_D */
  .kt2 0xB7B000 : { *(.kt2) *(.kt2_d) *(.rodata.str*) KEEP(*(.kt2_mark)) }   /* Test 59 merge: + strings */
  /DISCARD/ : { *(.comment) *(.note*) *(.eh_frame*) }
}
