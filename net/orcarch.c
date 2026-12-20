/* Test 52 (USER 2026-12-14): Sand-Stalkers - orc archers on the human archer's unit class.
   Test 53: their soldier character is the new row 69 (eq.c nchars), not the javelineer's row 9 any more; the factory and
   picture-name hooks below serve every new character.
   The unit factory 0x58F8F0 builds the class by soldier character: character 4 (C_HU_ARCHER) -> K2ArcherUnit + its view
   (case 0x58FAF6). Our soldier character 9 (eq.c ss_fopen) takes the same case (jump table 0x592D08 entry 9, patch script).
   K2ArcherUnit asks "am I drawn as the archer?" with `cmp [unit+0x18], 4` (the drawn character) in six places, switches to
   the sword character 2 (C_HU_1H_SWORD_ONLY, human) when caught in melee and back to character 4 afterwards. Here the six
   tests also accept 9, an orc archer switches to the orc infantry character 0x19 (C_ORC_INFANTRY.K2A, model3 of row 9, the
   orc sapper's own switch) and back to its own character (unit +0x14 = 9). Human archers (4) behave exactly as before.
   Test 54: the restored Javelineer (character 9) is an archer-class character too: the tests accept 9, switch-back pushes 9,
   the factory maps 9 to the archer case (nch_case) and its pictures are the Spearman's (nch_src).
   Each stub replaces the compare and its jump; registers and flags after it are as the game left them (targets reload). */
#define OA_ARCH(reg, skip, cont) \
    __asm__("cmpl $4, 0x18(%" reg ")\n\tje 1f\n\tcmpl $69, 0x18(%" reg ")\n\tje 1f\n\tcmpl $9, 0x18(%" reg ")\n\tje 1f\n" \
            "\tpushl $" skip "\n\tret\n1:\n\tpushl $" cont "\n\tret")
KTEXT __attribute__((naked)) void oa_c4a(void) { OA_ARCH("eax", "0x4FFD79", "0x4FFD52"); }   /* 0x4FFD4C cmp; jne (action 0x24 allowed) */
KTEXT __attribute__((naked)) void oa_c4b(void) { OA_ARCH("eax", "0x4FFDC9", "0x4FFDA2"); }   /* 0x4FFD9C (0x26) */
KTEXT __attribute__((naked)) void oa_c4c(void) { OA_ARCH("eax", "0x4FFE19", "0x4FFDF2"); }   /* 0x4FFDEC (0x28) */
KTEXT __attribute__((naked)) void oa_c4d(void) { OA_ARCH("edx", "0x50035B", "0x500352"); }   /* 0x50034C (vfunction 0x500300) */
KTEXT __attribute__((naked)) void oa_hit(void) { OA_ARCH("edx", "0x500424", "0x500399"); }   /* 0x50038F vfunction39: melee hit -> switch */
/* 0x5000A8 update: drawn as the archer -> archer branch 0x5001C8, else the sword branch 0x5000B2 */
KTEXT __attribute__((naked)) void oa_upd(void)
{
    __asm__("cmpl $4, 0x18(%ecx)\n\tje 1f\n\tcmpl $69, 0x18(%ecx)\n\tje 1f\n\tcmpl $9, 0x18(%ecx)\n\tje 1f\n"
            "\tpushl $0x5000B2\n\tret\n1:\n\tpushl $0x5001C8\n\tret");
}
/* 0x50019B `push 0; push 4; mov ecx,[ebp-8]` before vfunction31: switch back to the archer = the unit's own character */
KTEXT __attribute__((naked)) void oa_back(void)
{
    __asm__("pushl $0\n\tmovl -8(%ebp), %ecx\n\tcmpl $69, 0x14(%ecx)\n\tje 2f\n\tcmpl $9, 0x14(%ecx)\n\tje 2f\n"
            "\tpushl $4\n\tpushl $0x5001A2\n\tret\n2:\n\tpushl 0x14(%ecx)\n\tpushl $0x5001A2\n\tret");
}
/* 0x5003EC `push 0; push 2; mov ecx,[ebp-8]` before vfunction31: the sword set - orc infantry (0x19) for an orc archer */
KTEXT __attribute__((naked)) void oa_sw(void)
{
    __asm__("pushl $0\n\tmovl -8(%ebp), %ecx\n\tcmpl $69, 0x14(%ecx)\n\tjne 1f\n\tpushl $0x19\n\tpushl $0x5003F3\n\tret\n"
            "1:\n\tpushl $2\n\tpushl $0x5003F3\n\tret");
}

/* Test 53: new characters (eq.c nchars, CharInfo rows 69..).
   oa_fac (0x58F925 `cmp [ebp-0x14],0x44; ja default`): a new character takes the switch case of an existing one (nch_case);
   [ebp-0x14] is only the switch copy (the cases read the character from [ebp+0x10]). oa_char remembers it for the archer
   constructor, which hard-codes character 4 (`push 4` at 0x4FFCFA - in Test 52 the orc archers were therefore built as
   character 4, human archers): oa_ctor passes the remembered character instead (4 when none). */
__attribute__((used, section(".ktext_d"))) int oa_char;
KTEXT __attribute__((naked)) void oa_fac(void)
{
    __asm__("movl -0x14(%ebp), %eax\n\tmovl $0, oa_char\n\tcmpl $9, %eax\n\tje 3f\n\tcmpl $0x44, %eax\n\tjbe 1f\n"
            "3:\n"
            "\tpushl %eax\n\tcall nch_case\n\taddl $4, %esp\n\tcmpl $-1, %eax\n\tje 2f\n"
            "\tmovl -0x14(%ebp), %ecx\n\tmovl %ecx, oa_char\n\tmovl %eax, -0x14(%ebp)\n"
            "1:\n\tpushl $0x58F92F\n\tret\n2:\n\tpushl $0x592C27\n\tret");
}
KTEXT __attribute__((naked)) void oa_ctor(void)   /* 0x4FFCF6 `mov eax,[ebp+0x10]; push eax; push 4` */
{
    __asm__("movl 0x10(%ebp), %eax\n\tpushl %eax\n\tmovl oa_char, %eax\n\ttestl %eax, %eax\n\tjnz 1f\n\tmovl $4, %eax\n"
            "1:\n\tmovl $0, oa_char\n\tpushl %eax\n\tpushl $0x4FFCFC\n\tret");
}
/* 0x81C8D0 (thiscall, character, body/portrait): a new character's pictures are named as its source character's */
KTEXT __attribute__((naked)) void oa_names(void)
{
    /* Test 55c: the body pictures of 9 / 69-72 have names of their own (eq.c bfb_name; 0 = none -> as before) */
    __asm__("pushl %ecx\n\tpushl 12(%esp)\n\tpushl 12(%esp)\n\tcall bfb_name\n\taddl $8, %esp\n\tpopl %ecx\n\ttestl %eax, %eax\n\tjz 3f\n\tret $8\n3:\n"
            "\tmovl 4(%esp), %eax\n\tcmpl $9, %eax\n\tje 2f\n\tcmpl $69, %eax\n\tjl 1f\n2:\n\tpushl %ecx\n\tpushl %eax\n\tcall nch_src\n\taddl $4, %esp\n"
            "\tpopl %ecx\n\tmovl %eax, 4(%esp)\n1:\n\tpushl %ebp\n\tmovl %esp, %ebp\n\tsubl $8, %esp\n\tpushl $0x81C8D6\n\tret");
}
