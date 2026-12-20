/* ---- Multiplayer cosmetic equipment (included from net.c) ----
   The campaign item shop lives on the world map object [0xA62338], which does not exist outside the campaign.
   eq_init builds a minimal stand-in ("fake world") with only what the barracks item screens use:
     +0x78  -> building whose +0x24 is the item shop (0x63 per-item-type lists, ctor 0x4B6FD0)
     +0x1F8 -> WeaponMeshList (variant -> mesh)      +0x1FC -> WeaponNames
     +0x200 -> item inventory (ctor 0x4B8130)
   The world getters 0x5A2CB0/CE0/D10/D40/D60 are hooked to use it when the real world pointer is null.
   eq_fill replaces the shop's random stock for one item type with one free, stat-less level-1 item per look. */

#include "jobs.inc"
typedef void *(*fn_new)(u32);
#define G_NEW ((fn_new)0x8D5E88)
typedef void (*fn_del)(void*, u32);
#define G_DEL ((fn_del)0x8D5EB8)
typedef char *(*fn_root)(void);
#define G_ROOT ((fn_root)0x6A82D0)
typedef char *(TC *fn_lang)(void*);
#define G_LANG ((fn_lang)0x5ABBC0)
typedef void *(TC *fn_load)(void*, const char*);
#define MESH_LOAD ((fn_load)0x4ACB20)
#define NAME_LOAD ((fn_load)0x4ACDF0)
typedef void *(TC *fn_ctor)(void*);
#define INV_CTOR  ((fn_ctor)0x4B8130)
#define SHOP_CTOR ((fn_ctor)0x4B6FD0)
#define ITEM_CTOR ((fn_ctor)0x4B95F0)
typedef void (TC *fn_name)(void*, void*, void*);
#define ITEM_NAME ((fn_name)0x4B79E0)
typedef int (TC *fn_vsize)(void*);
#define V_SIZE ((fn_vsize)0x4BA0F0)
typedef void **(TC *fn_vat)(void*, int);
#define V_AT ((fn_vat)0x4B9670)
typedef void (TC *fn_vclr)(void*);
#define V_CLEAR ((fn_vclr)0x4B9DC0)
typedef void (TC *fn_vpush)(void*, void**);
#define V_PUSH ((fn_vpush)0x4BA0D0)

#define GDATA ((char*)0xA75198)

u32 eq_world[0x240/4];      /* fake world (0x22C used) */
static u32 eq_bld[0x40/4];
void *eq_fw;                /* = eq_world once built, read by the asm getter hooks */
static char eq_path[0x200] __attribute__((section(".ktext_d")));   /* co-op story 33: .bss full */

void *eq_init(void)
{
    if (eq_fw) return eq_fw;
    char *root = G_ROOT();
    char *lang = G_LANG(GDATA);
    if (!root) root = "";
    if (!lang) lang = "ENG";
    void *mesh = G_NEW(8);  if (!mesh) return 0;
    void *names = G_NEW(8); if (!names) return 0;
    void *inv = G_NEW(0xC); if (!inv) return 0;
    void *shop = G_NEW(0x7C0); if (!shop) return 0;
    memset(mesh, 0, 8); memset(names, 0, 8);
    SPRINTF(eq_path, "%s%s", root, "data\\units\\WeaponMeshList.txt");
    MESH_LOAD(mesh, eq_path);
    SPRINTF(eq_path, "%sdata\\text\\%s\\WeaponNames_%s.txt", root, lang, lang);
    NAME_LOAD(names, eq_path);
    INV_CTOR(inv);
    SHOP_CTOR(shop);
    memset(eq_world, 0, sizeof eq_world);
    memset(eq_bld, 0, sizeof eq_bld);
    eq_bld[0x24/4] = (u32)shop;
    eq_world[0x78/4] = (u32)eq_bld;
    eq_world[0x1F8/4] = (u32)mesh;
    eq_world[0x1FC/4] = (u32)names;
    eq_world[0x200/4] = (u32)inv;
    eq_fw = eq_world;
    return eq_fw;
}

static void *eq_new_item(void *shop, int type, int variant, int mesh, char *info)
{
    char *it = G_NEW(0xC0);
    if (!it) return 0;
    memset(it, 0, 0xC0);
    ITEM_CTOR(it);                      /* serial, no stat modifiers, level 1 */
    *(i32*)(it + 0x04) = type;
    *(short*)(it + 0x08) = 1;           /* level 1: every unit can wear it */
    *(short*)(it + 0x0A) = 0;
    *(short*)(it + 0x0C) = (short)variant;
    *(short*)(it + 0x0E) = (short)mesh; /* the look */
    *(i32*)(it + 0x10) = 0;             /* free */
    *(i32*)(it + 0x3C) = 1;             /* in shop */
    ITEM_NAME(shop, it, info);
    return it;
}

/* shop: the barracks' item shop; type: item type of the selected equipment slot */
/* v61c: special looks = armour grade 2 (Master's) on one job each: soldiers AND troop leader become another character
   (CharInfo id). Soldier stats stay the job's; only the leader's HP follows the character. Missions use Elf, Dwarf and male
   Dark Elf troops; Ogre and Lich only ever lead (no soldier precedent). */
struct eq_sp { int job, ch; const char *nm; };
static const struct eq_sp eq_spec[] = {
    { 5, 45, "Elf Warrior Armor" },        /* Knight */
    { 4, 53, "Dwarf Armor" },              /* H.Infantry  (1030.stg: Dwarf-led Dwarf troop) */
    { 27, 26, "Ogre Armor" },              /* Orc Heavy Infantry */
    { 21, 49, "Dark Elf Warrior Armor" },  /* Dark Knight (4000/4020.stg: male Dark Elf soldiers) */
    { 20, 54, "Lich Armor" },              /* Dark Fighter */
};
static const struct eq_sp *spec_for(int job)
{
    for (unsigned k = 0; k < sizeof eq_spec / sizeof eq_spec[0]; k++) if (eq_spec[k].job == job) return &eq_spec[k];
    return 0;
}
static int spec_char(int c)
{
    for (unsigned k = 0; k < sizeof eq_spec / sizeof eq_spec[0]; k++) if (eq_spec[k].ch == c) return 1;
    return 0;
}
/* look tiers each job uses in the campaign stage files (bit t = tier t), from all Mission\\*.stg placements */
static const unsigned short eq_tiers[64] = { 0x27, 0x3F7, 0x8D8F, 0x403, 0x135, 0x1D2B, 0x5, 0x1C1F, 0xF, 0x1, 0x1, 0x0, 0x1, 0x1, 0x1, 0x0, 0x1, 0x0, 0x5B, 0x9, 0x6B, 0xFF, 0x2B, 0x1FF, 0x81, 0x105, 0xA7, 0x1B5, 0x11, 0x1, 0x1, 0x1, 0x1, 0x1, 0x0, 0x0, 0x0, 0x0, 0x1, 0x0, 0x1, 0x0, 0x1, 0x1, 0x1, 0x1, 0x1, 0x0, 0x0, 0x0, 0x0, 0x0, 0x0, 0x0, 0x0, 0x1, 0x0, 0x0, 0x0, 0x0, 0x0, 0x0, 0x0, 0x0 };
/* Test 55 (USER 2026-12-15: Spellswords "let them have access to all dark elf fighter/knight looks"): the look tiers of a job;
   the Spellswords (69) get the D.Fighter's and the D.Knight's together (jobs 56+ otherwise only tier 0, as before) */
KTEXT __attribute__((noinline)) static unsigned eq_tier(int job)
{
    if (job == 69) return eq_tiers[20] | eq_tiers[21];
    if (job == 70) return eq_tiers[2] | eq_tiers[4];   /* Test 55: Sergeant Spearmen = Infantry + H.Infantry looks */
    return job >= 0 && job < 64 ? eq_tiers[job] : 0;
}
/* ---- TEST50 (USER 2026-12-14: community request - officer looks for ordinary troops, "they would need their own item name for
   example ... "Spike Helmet Orc""; USER: offer all looks to all the units they are compatible with; leave out Hugh, the
   Patriarch, the other character looks, Walter's Paladin look and the Ogres). Every body model has more looks than the Barracks
   offered (Dr.dray's codex, unit-assembly: K2UnitType body types; previews tools/looks): Human 17, Orc 9, Elf 8, Paladin 5. Looks
   3+ are the officer / elite meshes the campaign gives whole troops (2000.stg: Orc Infantry in look 4). One armour item per look,
   named, cosmetic like the other armour looks.
   The look rides in the item's variant (+0x0C) = LK_MARK + body * 16 + look; grade stays 0. WHY not the grade: the name builder
   FormatShopItemName 0x4B79E0 looks the name up by variant (0x5A2CE0, WeaponNames: troop armour = one entry, threshold 3) and
   uses it unchecked - a variant >= 3 gives NULL (that, and the grade prefix table, is why grades > 2 hung the list, v59i). So a
   look item never reaches 0x4B79E0: it is made with variant 0 (eq_new_item), and the only other caller that can meet it, the
   menu rebuild RebuildShopItemName 0x4B7480 (call at 0x4B74C2), goes through lk_rename. The variant is otherwise only an input
   of the item roll (0x5A2CB0 callers: 0x4B7632 roll, 0x552A29 constants). Saved with the item (first 0x40 bytes). */
#define LK_MARK 0x4C00
static const signed char lk_body[56] = { 0,0,0,0,0,0,6,0,0,-1, 0,0,-1,0,-1,-1,-1,-1,2,2, 2,2,2,1,1,1,1,1,1,-1,
    -1,-1,-1,-1,-1,0,-1,-1,-1,-1, -1,2,-1,-1,-1,-1,-1,-1,-1,-1, -1,-1,-1,-1,-1,-1 };   /* job -> body (rider's for cavalry) */
struct lk_it { unsigned char body, look; const char *nm; short job; };   /* job -1: jobs of that body without looks of their own */
static const struct lk_it lk_items[] = {
    { 1, 3, "Iron Cap Orc" }, { 1, 4, "Masked Orc" }, { 1, 5, "Spike Helmet Orc" }, { 1, 6, "Horned Visor Orc" },
    { 1, 7, "Skull Helm Orc" }, { 1, 8, "Great Horn Orc" },
    { 0, 3, "Full Plate" }, { 0, 4, "Black Spike Helm" }, { 0, 5, "Templar Helm" }, { 0, 6, "Raven Visor" },
    { 0, 7, "Barred Helm" }, { 0, 8, "Sallet Helm" }, { 0, 9, "Great Helm Knight" }, { 0, 10, "Horned Knight" },
    { 0, 11, "Skull Knight" }, { 0, 12, "Dark Horned Knight" },
    { 2, 3, "Gilded Crown Elf" }, { 2, 4, "Black Crown Elf" }, { 2, 5, "Crested Helm Elf" }, { 2, 6, "Beaked Helm Elf" },
    { 2, 7, "Plumed Helm Elf" },
    { 6, 3, "Dragon Helm Paladin" },
    /* Test 51 (USER 2026-12-14: "im happy for you to incorporate the looks in the barracks too perhaps you can add those for the
       exisiting elf warrior?"): the three light-elf looks for the Elf Archer (job 65: Elf body, looks 8-10 = C_HL_EA0-2) and the
       Elf Warrior (job 57: Human Elf Leader body, looks 3-5 = C_HL_EW0-2, the team-coloured copies; 0-2 stay the campaign's) */
    { 2, 8, "Golden Braid Elf", 65 }, { 2, 9, "Leaf Clasp Elf", 65 }, { 2, 10, "Antler Crown Elf", 65 },
    { 29, 3, "Golden Braid Elf", 57 }, { 29, 4, "Leaf Clasp Elf", 57 }, { 29, 5, "Antler Crown Elf", 57 },
    /* USER 2026-12-16 11:09 / 15:46: the Arein looks (scripts/tools/arein_gen.py; ea_variants): Elf Archer looks 11-13 = C_HL_AA0-2,
       Elf Warrior looks 6-8 = C_HL_AW0-2 */
    { 2, 11, "Arein Soldier Armor", 65 }, { 2, 12, "Arein Captain Armor", 65 }, { 2, 13, "Arein High Elf Armor", 65 },
    { 29, 6, "Arein Soldier Armor", 57 }, { 29, 7, "Arein Captain Armor", 57 }, { 29, 8, "Arein High Elf Armor", 57 },
    /* Battle Harness (USER 2026-12-16): the Dwarves' look 3 (ea_variants). Key DW_KEY, not the real body row 34: body * 16 codes
       0x210+ are the axe / shield / dwarf-weapon items' variants (AX_MARK, SH_MARK, DM_MARK); 31 (variants 0x4DF0-0x4DFF) is free */
    { 31, 1, "Horned Helm Dwarf" }, { 31, 2, "Winged Helm Dwarf" },   /* USER 2026-12-16 09:10: the game's other two dwarf looks too */
    { 31, 3, "Battle Harness" },
    { 31, 4, "Slayer" },   /* USER 2026-12-16 11:09: a Dwarf Slayer look (C_HL_DH1, scripts/tools/dwarf_slayer_gen.py) */
    { 31, 6, "Worn Battle Harness" },   /* Test 60 (USER 2026-12-18): the Battle Harness worn, with a long dark beard (C_HL_DH3, dwarf_worn_gen.py); look 5 is Thane's */
    /* Arein High Knights (USER 2026-12-16): their own looks 3-5 = C_HL_AK0-2 on the male elf (body row 33, key HK_KEY - body 33's
       codes 0x210+ are the weapon items' variants); armour page type 49 (A_HL_EL), pictures A_HL_EL19939-19941 */
    { 30, 3, "Arein Soldier Armor", 71 }, { 30, 4, "Arein Captain Armor", 71 }, { 30, 5, "Arein High Elf Armor", 71 },
};
#define DW_KEY 31   /* look-item key of the Dwarf body (lk_job_body) */
#define LK_N ((int)(sizeof lk_items / sizeof lk_items[0]))
#define EA_JOB 65   /* Test 51: Elf Archer */
#define EW_JOB 57   /* Elf Warrior */
#define SS_JOB 66   /* Test 52: Sand-Stalkers (orc archers) */
#define SS_CH 69    /* Test 53: their soldier character is a NEW CharInfo row 69 (Test 52 borrowed the javelineer's row 9 - given back) */
#define HM_JOB 67   /* Test 53: Heavy Maulers */
#define HM_CH 70
#define SW_JOB 69   /* Test 55: Spellswords */
#define SW_CH 71
#define SG_JOB 70   /* Test 55: Sergeant Spearmen */
#define SG_CH 72
#define DW_JOB 56   /* v93 Dwarf; Test 55 (USER 15:12): + Rupert's hammers / the Mauler axes -> soldier character DM_CH (mauler.c dm_fix) */
#define DM_CH 73
#define HK_JOB 71   /* USER 2026-12-16: Arein High Knights - male elves in the Arein armour with Gerald's moves */
#define HK_CH 75
#define HK_KEY 30   /* look-item key of their looks (lk_job_body; free: no job's body, variants 0x4DE0-0x4DEF) */
#define TK_JOB 72   /* USER 2026-12-18: Dwarf Battle Tank - one tank on the mortar man's classes (net/tank.c) */
#define TK_CH 76
#define TK_SLOT0 1076   /* its look: the catapult body type (row 8, K2UnitJob 75) look 1 = C_HU_DT0 (scripts/tools/tank) */
#define CN_JOB 73   /* USER 2026-12-19: Dwarven Cannoneers - the dwarf officer's hand cannon on the mortar man's classes (net/cannoneer.c) */
#define CN_CH 77    /* the cannon set: CharInfo = the Dwarf soldier's row 53 + K2UnitJob 76 (dwarf body 34 + C_DWARF_CANNONEER.K2A), class 12 */
#define CA_CH 78    /* the axe set (the mortar man's sword soldier 2's role): K2UnitJob 77 (C_DWARF_CANNONEER_AXE.K2A) - cannoneer.c cn_sw */
#define SC_JOB 74   /* USER 2026-12-20: Scorpion Catapult - an orc catapult on the Scorpion's back, on the mortar man's classes (net/scorpcat.c) */
#define SC_CH 79    /* CharInfo = the Scorpion's row 30 (size, speeds) with K2UnitJob 78 (Scorpion body 9 + C_SCORPION_CATAPULT.K2A), class 12 */
#define SM_CH 80    /* 64i (USER 2026-12-20 12:11, melee): the Scorpion Catapult's melee set - the same model (K2UnitJob 78) and look; the
                       mortar class fights only when the unit is NOT drawn as its catapult character (tank.c TK_CMP), so K2MortarUnit's
                       'switch to the sword soldier' (character 2) becomes 80 and its 'back to the mortar man' (12) 79 (tank.c tk_sw) */
#define SC_SLOT0 1087   /* its look: the Scorpion body type (row 9) look 1 = C_DU_SC0 (scripts/tools/scorpcat) */
#define SC_TSPD 50    /* its CharInfo turn_speed (the Scorpion's 400 = instant; the tank 35, the mortar man 70) */
#define SC_TURN 28    /* its CharInfo angle_div (the Scorpion's 128 is a siege-engine turn; below 30 = a soldier's turn, as the tank) */
#define TK_TSPD 35    /* USER 2026-12-19 16:08: the tank's CharInfo turn_speed (the catapult's 400 = instant) */
#define TK_TURN 28    /* Test 61e: CharInfo angle_div of the tank (the catapult's 300 kept it turning, never firing) */
#define TH_CH 74    /* USER 2026-12-16: Thane, a new hero - Rupert's row 36 (stats, class) with K2UnitJob 73 (dwarf body + C_THANE.K2A); thane.c */
KTEXT __attribute__((noinline)) static int lk_job_body(int job)
{
    if (job == EA_JOB) return 2;     /* Elf (the Dark Elf skeleton) */
    if (job == EW_JOB) return 29;    /* Human Elf Leader */
    if (job == SS_JOB) return 1;     /* Test 52: Sand-Stalkers wear the orc looks */
    if (job == HM_JOB) return lk_body[5];   /* Test 53: Heavy Maulers wear the Knight's (human) looks */
    if (job == 68) return lk_body[0];       /* Test 54: Javelineers wear the Archer's (human) looks */
    if (job == SW_JOB) return lk_body[20];  /* Test 55: Spellswords wear the Dark Elf Fighter / Knight (Elf) looks */
    if (job == SG_JOB) return lk_body[2];   /* Test 55: Sergeant Spearmen wear the Infantry's (human) looks */
    if (job == DW_JOB) return DW_KEY;       /* Battle Harness: Dwarves (body row 34) */
    if (job == HK_JOB) return HK_KEY;       /* Arein High Knights (male elf, body row 33) */
    if (job == CN_JOB) return DW_KEY;       /* USER 2026-12-19: Dwarven Cannoneers wear the Dwarves' looks (body row 34) */
    return job >= 0 && job < 56 ? lk_body[job] : -1;
}
KTEXT __attribute__((noinline)) static int lk_own(int job) { return job == EA_JOB || job == EW_JOB || job == HK_JOB; }
/* item k offered to / valid on a troop of this job: its body, and the job's own looks only (jobs with own looks) or the shared
   ones only (the others) - the Elf Archer shares the Elf body with the Dark Elves but not their helmets, and the reverse */
KTEXT __attribute__((noinline)) static int lk_fits(int k, int job)
{
    if (lk_items[k].body != lk_job_body(job)) return 0;
    int ij = lk_items[k].job ? lk_items[k].job : -1;
    return lk_own(job) ? ij == job : ij == -1;
}
KTEXT __attribute__((noinline)) static int lk_code(const char *it)   /* body * 16 + look, or -1 */
{
    int v = *(const short *)(it + 0x0C);
    return v >= LK_MARK && v < LK_MARK + 0x200 ? v - LK_MARK : -1;   /* Test 51: bodies up to 31 (Human Elf Leader = 29) */
}
KTEXT __attribute__((noinline)) static const char *lk_name(int code)
{
    for (int k = 0; k < LK_N; k++) if (lk_items[k].body * 16 + lk_items[k].look == code) return lk_items[k].nm;
    return "Armor";
}
/* thiscall replacement of the call 0x4B79E0 at 0x4B74C2 (RebuildShopItemName): ecx = shop, args (item, type info) */
/* Test 55 (USER 2026-12-15 14:11, Iddy: "add back the two handed axe to the maulers ... only allow two handed axes"): the Maulers'
   weapon item (type 54, Rupert's hammer) gets a sixth look in the Barracks - the human two-handed axe (the Knight's look mesh 163;
   in battle mauler.c hm_map gives the Mauler its turned, scaled copy 311). Its variant is AX_MARK (outside the look items' 0x4C00
   range): the name is set here and by lk_rename (the game names weapons by variant, which has no entry this high), and the troop
   page shows Data\Interface\ItemImage\E_HS_RP_R<AX_MARK>.dds = the game's picture of that axe (e_hu_2s01). */
/* USER 14:22 ("if you can add extra choices and scale the dwarf axe up go for it"): + the dwarf leaders' axes made long-handled
   (mesh 151 single blade -> 312, 171 double blade -> 313; pictures E_HS_RP_R19985 / 19986 rendered from them). */
#define AX_MARK 0x4E10
#define AX_N 3
static short ax_mesh[AX_N] __attribute__((section(".ktext_d"))) = { 163, 151, 171 };
static char ax_nm[AX_N][24] __attribute__((section(".ktext_d"))) = { "Two-Handed Axe", "Dwarven Long Axe", "Dwarven Long Twin Axe" };
/* USER 15:12 ("are there any other shield looks you can add? Scaled to the right size"): the Sergeant Spearmen's shield page
   (type 1) gets the five hero shields E_HS_TM2-6_L (meshes 130, 247-250; mauler.c eqr_fix gives character 72 their scaled copies
   319-323). Variants SH_MARK 0x4E20-0x4E24; pictures ItemImage E_HU_SS20000-20004.dds = the game's e_hs_tm_l00-04. */
#define SH_MARK 0x4E20
/* USER 15:47 ("any other shield designs ... from any of the hero characters?"; 15:48 not the orc / dark elf ones): + Walter's four
   paladin shields E_HP_WT_L_0 / 2 / 3 / 4 (287, 297, 299, 301 -> 332-335), variants 0x4E25-0x4E28, pictures E_HU_SS20005-20008 =
   the game's e_hp_wt_l00-03 */
#define SH_N 9
static short sh_mesh[SH_N] __attribute__((section(".ktext_d"))) = { 130, 247, 248, 249, 250, 287, 297, 299, 301 };
static char sh_nm[SH_N][24] __attribute__((section(".ktext_d"))) = { "Lion Shield", "Steel Round Shield", "Jewelled Shield", "Crested Heater Shield", "Heater Shield",
    "Walter's Cross Shield", "Walter's Banner Shield", "Walter's Crest Shield", "Walter's Dragon Shield" };
/* USER 15:12 ("add ruperts hammers/mauler axes to the dwarf custom job ... if you pick those weapons it loads ruperts moveset"): the
   Dwarves' weapon page (type 44, the dwarf axe) gets Rupert's five hammers and the Maulers' three axes as dwarf-sized meshes 360-367
   (scripts/tools/dwarf_mauler_gen.py); a Dwarf troop carrying one is built as character DM_CH (Rupert's moves, mauler.c dm_fix).
   Variants DM_MARK 0x4E30-0x4E37; pictures ItemImage E_HL_DA20016-20023.dds (the game's e_hs_rp_r00-04, our axe pictures). */
#define DM_MARK 0x4E30
#define DMW_N 8
static short dm_mesh[DMW_N] __attribute__((section(".ktext_d"))) = { 360, 361, 362, 363, 364, 365, 366, 367 };   /* (were 324-331: K2CorpseList slots) */
static char dm_nm[DMW_N][24] __attribute__((section(".ktext_d"))) = { "Rupert's War Hammer", "Rupert's Golden Maul", "Rupert's Hammer-Axe",
    "Rupert's Spiked Hammer", "Rupert's Winged Hammer", "Two-Handed Axe", "Dwarven Long Axe", "Dwarven Long Twin Axe" };
/* USER 2026-12-16 15:17 / 15:19: "Thane's War Hammer" (scripts/tools/thane_hammer_gen.py, WeaponList 372): Thane's own troop's
   weapon page (type 54, Rupert's hammers) shows it in place of Rupert's first hammer (variant 0 -> TW_MARK, mesh 372; picture
   ItemImage E_HS_RP_R20032.dds); in battle mauler.c / thane.c eqr_fix2 gives him mesh 372 (also for an army made earlier, which
   still carries Rupert's first hammer, mesh 42). */
#define TW_MARK 0x4E40
static char tw_nm[] __attribute__((section(".ktext_d"))) = "Thane's War Hammer";
static char tw_nm2[] __attribute__((section(".ktext_d"))) = "Thane's Black War Hammer";   /* USER 15:35 "Offer both ... for player choice": TW_MARK + 1, mesh 373, picture E_HS_RP_R20033 */
/* Arein High Knights (USER 2026-12-16 18:07, weapon "Both as Barracks choices": an elven greatsword by default, Gerald's sword as an
   item): their weapon page is Gerald's sword (item type 51, model E_HP_GR: his four blades, meshes 27 / 197 / 201 / 202). The
   first item becomes the Arein greatsword (variant HS_MARK, mesh 374, picture ItemImage E_HP_GR20048.dds), Gerald's first blade
   follows as an item of its own (HS_MARK + 1, mesh 375 = his blade re-seated on the hand, picture E_HP_GR20049 = the game's
   e_hp_gr00); his other three stay the game's items. In battle mauler.c eqr_fix gives character HK_CH the hand copies
   (scripts/tools/highknight_sword.py: 374-378). */
#define HS_MARK 0x4E50
static char hs_nm[2][20] KT2_D = { "Arein Greatsword", "Gerald's Sword" };
/* Kendal's KUF2 look (USER 2026-12-19 08:25 "using this kendal blend file from KUF 2 ... make a second look for kendal"; 09:1x
   "Barracks armour item", "Tabard in team colour"): Kendal's body type (row 16, K2UnitJob 31 C_KENDAL.K2A, look 0 = C_HP_KD) gets
   look 1 = C_HP_KDX0 (scripts/tools/kendal: the KUF2 model on his own skeleton; tabard = team object, group C_HP_KDX0_TEAM), mesh
   slot KX_SLOT0. His hero armour page (item type 62, A_HP_KD) offers it as an item of its own (variant KX_MARK, picture ItemImage
   A_HP_KD<KX_MARK>.dds); look_sync sets the hero record's leader look (+0x30) to 1 while he wears it, 0 otherwise. Cosmetic. */
#define KX_SLOT0 1086   /* free (900-1088: AW 1083-1085 below, EA 1089 above) */
#define KX_MARK 0x4E60
#define KD_CH 37        /* Kendal's character (CharInfo row; troop +0x28) */
#define KD_ARM 62       /* his armour item type A_HP_KD */
static char kx_nm[] KT2_D = "Kendal's Templar Plate";
/* + his KUF2 weapons (USER 09:1x "Yes, as weapon items"; scripts/tools/kendal/kendal_weapons.py): the mace on his right-weapon page
   (type 60, E_HP_KD_R) = WeaponList 379 E_HP_KDX_R, the spiked warhammer on his left-weapon page (type 61, E_HP_KD_L) = 380
   E_HP_KDX_L, variants KW_MARK / + 1 (pictures ItemImage E_HP_KD_R20080 / E_HP_KD_L20081). The item's mesh goes straight to the
   hand slot (0x6BB730: item first), built in that hand dummy's frame. */
#define KW_MARK 0x4E70
static char kw_nm[2][28] KT2_D = { "Kendal's Templar Mace", "Kendal's Templar Warhammer" };
/* Dwarven Cannoneers' cannon looks (USER 2026-12-19 14:59 "3 or 4 recoloured ... 1 or 2 different shaped versions"; 15:00 "it is
   selectable in the barracks" = the Dwarven Cannon item, type 45 E_HL_DC, WeaponMeshList -> 174): on the Cannoneers' type 45 list
   after the game's cannon, variants CN_MARK + i with meshes 382 + i (scripts/tools/cannoneer/cannon_looks.py; pictures ItemImage
   E_HL_DC<variant>.dds). In battle the item lands in slot 2; mauler.c eqr_fix shows its hand mesh in slot 0 (the cannon in his
   hands) and its back copy (388 + i) in slot 2. Cosmetic. */
#define CN_MARK 0x4E80
#define CN_N 6
static char cn_nm[CN_N][32] KT2_D = { "Bronze Dwarven Cannon", "Black and Gold Dwarven Cannon", "Runed Dwarven Cannon",
                                       "Verdigris Dwarven Cannon", "Long Dwarven Cannon", "Dwarven Blunderbuss" };
KTEXT __attribute__((noinline)) void lk_rename_c(void *shop, char *it, char *info)
{
    int hv = it ? *(short *)(it + 0x0C) - HS_MARK : -1;
    if (hv == 0 || hv == 1) { SPRINTF(it + 0x40, "%s", hs_nm[hv]); return; }
    if (it && *(short *)(it + 0x0C) == TW_MARK) { SPRINTF(it + 0x40, "%s", tw_nm); return; }
    if (it && *(short *)(it + 0x0C) == KX_MARK) { SPRINTF(it + 0x40, "%s", kx_nm); return; }   /* Kendal's KUF2 look */
    { int kv = it ? *(short *)(it + 0x0C) - KW_MARK : -1; if (kv == 0 || kv == 1) { SPRINTF(it + 0x40, "%s", kw_nm[kv]); return; } }   /* his KUF2 weapons */
    { int cv = it ? *(short *)(it + 0x0C) - CN_MARK : -1; if (cv >= 0 && cv < CN_N) { SPRINTF(it + 0x40, "%s", cn_nm[cv]); return; } }   /* the cannon looks */
    if (it && *(short *)(it + 0x0C) == TW_MARK + 1) { SPRINTF(it + 0x40, "%s", tw_nm2); return; }
    int av = it ? *(short *)(it + 0x0C) - AX_MARK : -1;
    if (av >= 0 && av < AX_N) { SPRINTF(it + 0x40, "%s", ax_nm[av]); return; }   /* Test 55 */
    int sv = it ? *(short *)(it + 0x0C) - SH_MARK : -1;
    if (sv >= 0 && sv < SH_N) { SPRINTF(it + 0x40, "%s", sh_nm[sv]); return; }
    int dv = it ? *(short *)(it + 0x0C) - DM_MARK : -1;
    if (dv >= 0 && dv < DMW_N) { SPRINTF(it + 0x40, "%s", dm_nm[dv]); return; }
    int c = it ? lk_code(it) : -1;
    if (c < 0) { ITEM_NAME(shop, it, info); return; }
    SPRINTF(it + 0x40, "%s", lk_name(c));
}
KTEXT __attribute__((naked)) void lk_rename(void)
{
    __asm__("pushl 8(%esp)\n\tpushl 8(%esp)\n\tpushl %ecx\n\tcall lk_rename_c\n\taddl $12, %esp\n\tret $8");
}
/* Barracks shop: one item per look of the troop's body (armour slot types only).
   TEST50b (USER 2026-12-14: Orc and Elf look items listed twice, "the leather armor looks in between"): the troop page lists every
   armour type of the job's WorldMap_TroopInfo range (K2MenuTrpInfoAndBrck::FUN_00704c20 case -99: DAT_00a75198.FUN_006b6d70()
   ->FUN_007a8dd0(job) = 0x18-byte row, armour min/max at +0x10/+0x14; e.g. Orc Infantry 32..33, Dark Elf Archer 35..36) and fills
   each type -> the looks only go with the range's FIRST type. */
KTEXT __attribute__((noinline)) static int lk_first_type(int job)
{
    void *tb = ((void *(TC *)(void *))0x6B6D70)((void *)0xA75198);
    if (!tb || !*(void **)tb) return -1;
    char *rec = ((char *(TC *)(void *, int))0x7A8DD0)(tb, job);
    return rec ? *(i32 *)(rec + 0x10) : -1;
}
KTEXT __attribute__((noinline)) static void lk_shop(void *shop, void *list, int type, int job, char *info)
{
    int b = lk_job_body(job);
    if (b < 0) return;
    int ft = lk_first_type(job);
    if (ft >= 0 && type != ft) return;
    for (int k = 0; k < LK_N; k++) {
        if (!lk_fits(k, job)) continue;
        char *it = eq_new_item(shop, type, 0, -1, info);       /* variant 0: a valid name first */
        if (!it) continue;
        *(short *)(it + 0x0C) = (short)(LK_MARK + b * 16 + lk_items[k].look);
        SPRINTF(it + 0x40, "%s", lk_items[k].nm);
        V_PUSH(list, (void **)&it);
    }
}
/* ---- Test 51 (USER 2026-12-14): Elf Archer + team-coloured light elves. Six looks are added to two body types (K2UnitType
   mesh variants, the way rn_variant adds E.Regnier's): Elf (row 2, the Dark Elf skeleton; reached through K2UnitJob 14
   C_ELF_ARCHER) gets looks 8-10 = C_HL_EA0-2 (the light-elf bodies re-bound to C_ELF.SAF), Human Elf Leader (row 29, K2UnitJob 46)
   gets 3-5 = C_HL_EW0-2 (the same bodies with the team-coloured cloth; looks 0-2 stay the campaign's). Mesh slots 1089-1094 (the
   free top of the 0..1099 table, below E.Regnier's 1095). Files: assets/elf/units (scripts/tools/elf_gen.py), loose Data\Units.
   Which troops: job 65 (Elf Archer) always wears 8-10, job 57 (Elf Warrior) 3-5 - nj_map, applied to army troops (look_sync),
   to each soldier when a troop is built (nj_look, hook 0x55D354) and queued by the preload (net.c lk_pre_c: an Elf / Human Elf
   Leader model preloads these looks too, so a mapped look is always loaded); net.c lk_view_c draws the plain look if one is not. */
#define EA_SLOT0 1089
#define EW_SLOT0 1092
KTEXT __attribute__((noinline)) static int ea_pfx(const char *s, const char *p)
{
    while (*p) { int c = *s >= 'A' && *s <= 'Z' ? *s + 32 : *s; if (c != *p) return 0; s++; p++; }
    return 1;
}
/* add looks have..have+cnt-1 = {slot0 + k, "<pfx><k>.SMF"} to the body type of K2UnitJob uj; 1 = present (added now or before) */
KT2 __attribute__((noinline)) static int ea_add(int uj, int have, const char *first, const char *pfx, int slot0, int cnt)   /* .kt2 (Arein looks: .ktext full) */
{
    void *mgr = ((void *(*)(void))0x6A4820)();
    if (!mgr) return 0;
    char *bt = ((char *(TC *)(void *, int))0x6C30D0)(mgr, uj);
    if (!bt) return 0;
    char **v = (char **)(bt + 0x8c);
    if (!v[0] || v[1] < v[0] || (v[1] - v[0]) % 0x44 || !ea_pfx(v[0] + 4, first)) return 0;   /* not loaded / not that body */
    int n = (int)(v[1] - v[0]) / 0x44;
    if (n == have + cnt && *(i32 *)(v[0] + have * 0x44) == slot0) return 1;                  /* already added */
    if (n != have) return 0;                                                                   /* changed by something else */
    char *b = ((char *(*)(unsigned))0x8D5E88)((have + cnt) * 0x44);                           /* the game's operator new */
    if (!b) return 0;
    for (int i = 0; i < have * 0x44; i++) b[i] = v[0][i];
    for (int k = 0; k < cnt; k++) {
        char *e = b + (have + k) * 0x44; for (int i = 0; i < 0x44; i++) e[i] = 0;
        *(i32 *)e = slot0 + k;
        int q = 0; while (pfx[q]) { e[4 + q] = pfx[q]; q++; }
        e[4 + q] = (char)('0' + k); e[5 + q] = '.'; e[6 + q] = 'S'; e[7 + q] = 'M'; e[8 + q] = 'F';
    }
    v[0] = b; v[1] = b + (have + cnt) * 0x44; v[2] = v[1];                                      /* old buffer left alone */
    ls_log("Test 51: looks %d-%d added to the body type of model %d (mesh slots %d..)", have, have + cnt - 1, uj, slot0);
    return 1;
}
/* Battle Harness (USER 2026-12-16 07:50, a dwarf render: "make a skin for the model based on this render ... a new item such as
   "Battle Harness" to equip it in their armor slot and added to the look id table"): the Dwarf body type (row 34; reached through
   K2UnitJob 54 C_DWARF.K2A, also used by 72 C_DWARF_MAULER.K2A) gets look 3 = C_HL_DH0 (scripts/tools/dwarf_harness_gen.py:
   great helm, pauldrons, lamellar skirt, the dwarf repainted), mesh slot 1096. Looks 0-2 (hood, horned, winged) are the game's. */
#define DH_SLOT0 1072   /* Test 61b: was 1096 (looks 3-6 in 1096-1099). Slot 1099, the table's last, is the word just before the
   kernel's material table (+0x1138): a mesh piece with no material ("booking" attachment points, material -1) releases "material
   -1" = whatever mesh is in slot 1099 on every unload. Empty in the game; the Worn Battle Harness put a mesh there in Test 60, and
   after a few battles the game "deleted" it and crashed (Release 0x8922E0, minidump 2026-12-18 16:38). 1072-1075: free (900-1075). */
/* Arein looks (USER 2026-12-16): after the light-elf looks - Elf Archer 11-13 = C_HL_AA0-2 (slots 1080-1082), Elf Warrior 6-8 =
   C_HL_AW0-2 (1083-1085), in the free 900-1088 (props are 401-899, the K2CorpseList meshes 314-348, weapons up to 373) */
#define AA_SLOT0 1080
#define AW_SLOT0 1083
#define AK_SLOT0 1077   /* Arein High Knights: the male elf (body 33, K2UnitJob 74) looks 3-5 = C_HL_AK0-2 (scripts/tools/arein_male.py) */
KT2 void ea_variants(void)   /* .kt2: .ktext full (Arein looks) */
{
    ea_add(14, 8, "c_du_el.", "C_HL_EA", EA_SLOT0, 3);
    ea_add(46, 3, "c_hl_e00.", "C_HL_EW", EW_SLOT0, 3);
    ea_add(14, 11, "c_du_el.", "C_HL_AA", AA_SLOT0, 3);    /* order: after the three above (ea_add checks the count it extends) */
    ea_add(46, 6, "c_hl_e00.", "C_HL_AW", AW_SLOT0, 3);
    ea_add(54, 3, "c_hl_d00.", "C_HL_DH", DH_SLOT0, 4);   /* looks 3-6: Battle Harness C_HL_DH0, Slayer C_HL_DH1, Thane's C_HL_DH2, Worn Battle Harness C_HL_DH3 (slots 1072-1075; Test 61b - never 1099, see DH_SLOT0) */
    ea_add(74, 3, "c_dl_me00.", "C_HL_AK", AK_SLOT0, 3);  /* Arein High Knights: male elf looks 3-5 (slots 1077-1079; looks 0-2 the game's) */
    ea_add(75, 1, "c_hu_cp.", "C_HU_DT", TK_SLOT0, 1);
    ea_add(24, 1, "c_du_sp.", "C_DU_SC", SC_SLOT0, 1);    /* USER 2026-12-20: Scorpion Catapult - the Scorpion body's look 1 (slot 1087) */
    ea_add(31, 1, "c_hp_kd.", "C_HP_KDX", KX_SLOT0, 1);   /* USER 2026-12-19: Kendal's KUF2 look - his body's look 1 (slot 1086) */    /* USER 2026-12-18: Dwarf Battle Tank - the catapult body's look 1 (slot 1076) */
}
/* Test 61b: CStrKernel::ReleaseResourceSlot (0x87E020, a material slot) also takes -1 (a material-less mesh piece) and then
   releases [kernel+0x1134] - mesh slot 1099. Our own looks no longer use 1099 (DH_SLOT0); this guard makes -1 a no-op anyway.
   0x87E023 `mov eax,[ebp+8]; push esi; lea esi,[ecx+eax*4]` -> back at 0x87E02A, or for a slot < 0 to 0x87E044 (pop ebp; ret 4). */
KT2 __attribute__((naked, used)) void rs_guard(void)
{
    __asm__("movl 8(%ebp), %eax\n\ttestl %eax, %eax\n\tjs 1f\n\tpushl %esi\n\tleal (%ecx,%eax,4), %esi\n\tpushl $0x87E02A\n\tret\n"
            "1:\n\tpushl $0x87E044\n\tret");
}
/* Test 61c (USER 2026-12-19: Iddy / Swipez / CrimsonSpark / ArchNeo - 6-player IceStorm Invasion Randomiser, every PC crashed at
   wave 7; 3-player Ruin Randomiser twice): 5 minidumps, all c0000005 in CStrAniSampledKeyFrame::SamplePosition 0x8937E3 <-
   CStrBone::SamplePosition 0x893950 <- CStrAniObject::HandleMessage 0x898E90 (message 0x3F0) <- UnitAnim_ProcessEvents 0x82A07F,
   a K2A "play motion" event: motion 121 / 122 / 124 (the human K2As' slot 0x14, big-hit reactions 8 + 121-124) asked of a
   skeleton with fewer motions - [bone+0x310][motion] read past the bone's tracks (+0x210 of them). The game's own root-motion
   message 0x3E9 (0x893580) refuses a motion >= the skeleton's count ([set+4]); 0x3E8 (length), 0x3F0 (sample), 0x44D (main motion
   -> +0x80, posed every frame without a check) and 0x44E / 0x44F (blend motions, -1 = none) do not. am_guard (0x898E90, the
   message handler's entry): a motion >= the skeleton's count becomes 0 (0x3E8 / 0x3F0 / 0x44D) or -1 (0x44E / 0x44F; negative values are left as the game sent them) - the unit stands
   instead of the game crashing - and the first 24 are logged with the skeleton's file name, to find the unit behind it. */
__attribute__((used, section(".ktext_d"))) int am_n;
KT2 __attribute__((used, noinline)) void am_bad(int msg, int m, char *set)
{
    if (++am_n > 24) return;
    int fix = (msg == 0x44E || msg == 0x44F) ? -1 : 0;
    ls_log("animation guard: message %x asked for motion %d of %s, which has %d motions - the game would have crashed", msg, m, (int)(set + 0x18), *(int *)(set + 4));
    ls_log("   (motion %d used instead)", fix, 0, 0, 0);
}
KT2 __attribute__((naked, used)) void am_guard(void)
{
    __asm__("pushl %ebp\n\tmovl %esp, %ebp\n\tpushl %ebx\n\tpushl %esi\n"
            "\tmovl 8(%ebp), %eax\n"
            "\tcmpl $0x3E8, %eax\n\tje 1f\n\tcmpl $0x3F0, %eax\n\tje 1f\n\tcmpl $0x44D, %eax\n\tje 1f\n"
            "\tcmpl $0x44E, %eax\n\tje 2f\n\tcmpl $0x44F, %eax\n\tje 2f\n\tjmp 9f\n"
            "1:\n\tmovl 0x7C(%ecx), %edx\n\ttestl %edx, %edx\n\tjz 9f\n\tmovl 4(%edx), %eax\n\ttestl %eax, %eax\n\tjle 9f\n"
            "\tmovl 0xC(%ebp), %eax\n\ttestl %eax, %eax\n\tjs 9f\n\tcmpl 4(%edx), %eax\n\tjl 9f\n"
            "\tpushl %ecx\n\tpushl %edx\n\tpushl %eax\n\tpushl 8(%ebp)\n\tcall am_bad\n\taddl $12, %esp\n\tpopl %ecx\n"
            "\tmovl $0, 0xC(%ebp)\n\tjmp 9f\n"
            "2:\n\tmovl 0xC(%ebp), %eax\n\tcmpl $-1, %eax\n\tje 9f\n\tmovl 0x7C(%ecx), %edx\n\ttestl %edx, %edx\n\tjz 9f\n"
            "\tcmpl $0, 4(%edx)\n\tjle 9f\n\ttestl %eax, %eax\n\tjs 9f\n\tcmpl 4(%edx), %eax\n\tjl 9f\n"
            "\tpushl %ecx\n\tpushl %edx\n\tpushl %eax\n\tpushl 8(%ebp)\n\tcall am_bad\n\taddl $12, %esp\n\tpopl %ecx\n"
            "\tmovl $-1, 0xC(%ebp)\n"
            "9:\n\tpushl $0x898E95\n\tret");
}
/* Test 61c (minidump 2026-12-16 14:10): K2LayerMiniMap::UpdateTacticalMapInput 0x43DC80 reads its troop's value (Troop_GetFloat1910,
   0x431EE0) with [layer+0x7B0] = 0 - no troop (gone) -> c0000005 reading 0x1910. mm_guard (0x43DCA4): no troop -> the function's
   own "value <= 0" exit (0x43E289), as if the troop had nothing left. */
KT2 __attribute__((naked, used)) void mm_guard(void)
{
    __asm__("movl 0x7B0(%ecx), %ecx\n\ttestl %ecx, %ecx\n\tjz 1f\n\tpushl $0x43DCAF\n\tpushl $0x431EE0\n\tret\n"
            "1:\n\tpushl $0x43E289\n\tret");
}
/* Test 58 (Iddy's video 2026-12-17: an Elf Warrior troop with "Arein Soldier Armor" equipped fought in the plain elf look, solo
   Troop Battle): the preload 0x6BB010 clamps the look to the body type's look count (0x6BB060 -> [ebp+0xC] = count - 1) BEFORE
   lk_pre_c (0x6BB246) can call ea_variants - and on a stage load the body type is read fresh, with only the game's looks. Look 6
   became 2, lk_pre_c then queued the light-elf looks 3-5 only, look 6 never loaded and lk_view_c drew the plain look. Same for
   the Dwarf's Battle Harness / Slayer / Thane looks (3-5 -> 2) and the Elf Archer's 8-13. Now ea_variants runs right after the
   body type is fetched (0x6BB043, mov [ebp-0xD4],eax), so the count already includes our looks and the record's look loads. */
KT2 __attribute__((naked, used)) void pre_ea(void)   /* 0x6BB043, bytes 89852cffffff */
{ __asm__("movl %eax, -0xd4(%ebp)\n\tpushal\n\tcall ea_variants\n\tpopal\n\tpushl $0x6BB049\n\tret"); }
/* body type row of a K2UnitJob model (2 Elf, 29 Human Elf Leader), -1 if unknown */
KTEXT int ea_body(int uj)
{
    void *m = ((void *(*)(void))0x6A4820)();
    char *r = m && uj >= 0 && uj < 0x4F ? ((char *(TC *)(void *, int))0x6C3010)(m, uj) : 0;   /* Battle Harness: + rows 72-78 (mauler.c uj_get; 72 = the Rupert-moves dwarf; 76 / 77 the Cannoneers; 78 the Scorpion Catapult) */
    return r ? *(i32 *)(r + 0x24) : -1;
}
KTEXT int nj_map(int job, int look)
{
    if (job == EA_JOB) return look >= 8 && look <= 13 ? look : look >= 0 && look <= 2 ? look + 8 : 8;   /* + 11-13: Arein */
    if (job == EW_JOB) return look >= 3 && look <= 8 ? look : look >= 0 && look <= 2 ? look + 3 : 3;    /* + 6-8: Arein */
    if (job == HK_JOB) return look >= 3 && look <= 5 ? look : look >= 0 && look <= 2 ? look + 3 : 3;    /* Arein High Knights */
    if (job == TK_JOB) return 1;                                                                        /* Dwarf Battle Tank: C_HU_DT0 */
    if (job == SC_JOB) return 1;                                                                        /* Scorpion Catapult: C_DU_SC0 */
    return look;
}
KTEXT int nj_look(unsigned char *rec, int look)   /* 0x55D354 (after ogre_var): STG troop record, look of this soldier */
{
    return rec ? nj_map(*(short *)(rec + 0x1c4), look) : look;
}
/* look_sync: a look item on a troop of its body -> that look; on another body (moved via the storehouse) -> look 0. 1 = handled */
KTEXT __attribute__((noinline)) static int lk_sync(char *t, char *it)
{
    int c = lk_code(it);
    if (c < 0) return 0;
    int job = *(i32 *)(t + 0x48), ok = 0;
    for (int k = 0; k < LK_N; k++) if (lk_items[k].body * 16 + lk_items[k].look == c && lk_fits(k, job)) ok = 1;
    *(i32 *)(t + 0x38) = ok ? (c & 15) : 0;   /* Test 51: only a look of this job (0 -> nj_look gives the elf jobs their first) */
    return 1;
}
KT2 void eq_fill(void *shop, int type, char *troop)   /* .kt2 (Arein High Knights: .ktext full) */
{
    if (!shop || type < 0 || type >= 0x63) return;
    void *tblo = *(void**)(GDATA + 0x5B4);
    if (!tblo || !*(void**)tblo) return;
    char *info = (char*)*(void**)tblo + type * 0x12C;
    void *list = (char*)shop + type * 0x14;
    int i, n = V_SIZE(list);
    for (i = 0; i < n; i++) { void *p = *V_AT(list, i); if (p) G_DEL(p, 0xC0); }
    V_CLEAR(list);
    int nv = *(short*)(info + 0x2A);
    u32 *ml = eq_fw ? (u32*)eq_world[0x1F8/4] : 0;
    int npairs = 0; i32 *pairs = 0;
    if (ml && (u32)type < ml[0] && ml[1]) {
        npairs = ((i32*)ml[1])[type * 2];
        pairs = (i32*)((i32*)ml[1])[type * 2 + 1];
    }
    int made = 0;
    if (pairs && npairs > 0) {
        int lastmesh = -100000;
        for (i = 0; i < npairs && i < 64; i++) {
            int v = i ? pairs[(i - 1) * 2] : 0;      /* first variant that maps to this pair */
            int mesh = pairs[i * 2 + 1];
            if (nv > 0 && v >= nv) break;            /* the campaign never rolls past nv */
            if (mesh == lastmesh) continue;
            lastmesh = mesh;
            void *it = eq_new_item(shop, type, v, mesh, info);
            if (it) { V_PUSH(list, &it); made++; }
        }
    }
    if (made && type == 54 && troop && *(i32 *)(troop + 0x48) == HM_JOB) {   /* Test 55: + the axes for the Maulers */
        for (int a = 0; a < AX_N; a++) {
            char *it = eq_new_item(shop, type, 0, ax_mesh[a], info);
            if (it) { *(short *)(it + 0x0C) = (short)(AX_MARK + a); SPRINTF(it + 0x40, "%s", ax_nm[a]); V_PUSH(list, (void **)&it); made++; }
        }
    }
    if (made && type == 1 && troop && *(i32 *)(troop + 0x48) == SG_JOB) {   /* + the hero shields for the Sergeant Spearmen */
        for (int a = 0; a < SH_N; a++) {
            char *it = eq_new_item(shop, type, 0, sh_mesh[a], info);
            if (it) { *(short *)(it + 0x0C) = (short)(SH_MARK + a); SPRINTF(it + 0x40, "%s", sh_nm[a]); V_PUSH(list, (void **)&it); made++; }
        }
    }
    if (made && type == 51 && troop && *(i32 *)(troop + 0x48) == HK_JOB) {   /* Arein High Knights: the Arein greatsword first */
        int k, n2 = V_SIZE(list);
        for (k = 0; k < n2; k++) {
            char *it = *(char **)V_AT(list, k);
            if (it && *(short *)(it + 0x0C) == 0) { *(short *)(it + 0x0C) = HS_MARK; *(short *)(it + 0x0E) = 374; SPRINTF(it + 0x40, "%s", hs_nm[0]); break; }
        }
        char *g = eq_new_item(shop, type, 0, 375, info);    /* + Gerald's first blade */
        if (g) { *(short *)(g + 0x0C) = (short)(HS_MARK + 1); SPRINTF(g + 0x40, "%s", hs_nm[1]); V_PUSH(list, (void **)&g); made++; }
    }
    if (made && type == 54 && troop && *(i32 *)(troop + 0x4c) == 0 && *(i32 *)(troop + 0x28) == TH_CH) {   /* Thane's War Hammer */
        int k, n2 = V_SIZE(list);
        for (k = 0; k < n2; k++) {
            char *it = *(char **)V_AT(list, k);
            if (it && *(short *)(it + 0x0C) == 0) { *(short *)(it + 0x0C) = TW_MARK; *(short *)(it + 0x0E) = 372; SPRINTF(it + 0x40, "%s", tw_nm); break; }
        }
        char *it2 = eq_new_item(shop, type, 0, 373, info);     /* + the black and gold one */
        if (it2) { *(short *)(it2 + 0x0C) = (short)(TW_MARK + 1); SPRINTF(it2 + 0x40, "%s", tw_nm2); V_PUSH(list, (void **)&it2); made++; }
        for (int a = 0; a < AX_N; a++) {   /* USER 15:41: "he has access to the double handed axes like the dwarves and maulers do":
                                              the Maulers' axe items (AX_MARK, their pictures E_HS_RP_R19984-19986) with the dwarf-sized
                                              meshes 365-367 (the Dwarves' DM items 5-7; eqr_fix2 keeps them, Rupert's moves as theirs) */
            char *ax = eq_new_item(shop, type, 0, 365 + a, info);
            if (ax) { *(short *)(ax + 0x0C) = (short)(AX_MARK + a); SPRINTF(ax + 0x40, "%s", ax_nm[a]); V_PUSH(list, (void **)&ax); made++; }
        }
    }
    if (made && type == 45 && troop && *(i32 *)(troop + 0x48) == CN_JOB) {   /* + the cannon looks for the Dwarven Cannoneers */
        for (int a = 0; a < CN_N; a++) {
            char *it = eq_new_item(shop, type, 0, 382 + a, info);
            if (it) { *(short *)(it + 0x0C) = (short)(CN_MARK + a); SPRINTF(it + 0x40, "%s", cn_nm[a]); V_PUSH(list, (void **)&it); made++; }
        }
    }
    if (made && type == 44 && troop && *(i32 *)(troop + 0x48) == DW_JOB) {   /* + Rupert's hammers and the Mauler axes for the Dwarves */
        for (int a = 0; a < DMW_N; a++) {
            char *it = eq_new_item(shop, type, 0, dm_mesh[a], info);
            if (it) { *(short *)(it + 0x0C) = (short)(DM_MARK + a); SPRINTF(it + 0x40, "%s", dm_nm[a]); V_PUSH(list, (void **)&it); made++; }
        }
    }
    if (!made) {
        /* v59c: armour has one look entry; the campaign varies it by grade (+0x0A: 0 Improved, 1 Enhanced, 2 Master's - the
           names in ItemTypeInfo). Body mesh override via +0x0E did nothing (v59b). Offer each grade. */
        unsigned mask = 1;
        int job = troop ? *(i32*)(troop + 0x48) : -1;
        if ((type >= 15 && type <= 19) || (type >= 32 && type <= 36)) {   /* troop armour: one item per look tier the job has */
            mask = eq_tier(job) ? eq_tier(job) : 1;   /* Test 55: eq_tier (Spellswords = D.Fighter + D.Knight) */
            if (job == 6) mask |= 2;   /* Paladin look 1 (winged helmets) works but no mission uses it */
            mask &= 7;   /* v59i: grades above 2 hang the item list (Infantry, scrolling) - only grades 0-2 are safe */
            /* v93d: the special looks (Dwarf/Elf/Ogre/Dark Elf/Lich armour) are gone - those are real jobs 56-60 now */
        }
        for (i = 0; i < 16; i++) {
            if (!(mask & (1u << i))) continue;
            void *it = eq_new_item(shop, type, 0, -1, info);
            if (!it) continue;
            *(short*)((char*)it + 0x0A) = (short)i;
            ITEM_NAME(shop, it, info);
            {   /* v61: name the special looks so the list says what they do (name string at +0x40) */
                const char *nm = 0;
                int armour = (type >= 15 && type <= 19) || (type >= 32 && type <= 36);
                if (armour && job == 6 && i == 1) nm = "Winged Paladin Armor";
                else if (armour && job == 6 && i == 2) nm = "Gold Paladin Armor";
                if (nm) SPRINTF((char *)it + 0x40, "%s", nm);
            }
            V_PUSH(list, &it);
        }
        if (type == KD_ARM && troop && *(i32 *)(troop + 0x4c) == 0 && *(i32 *)(troop + 0x28) == KD_CH) {   /* Kendal's KUF2 look */
            char *kx = eq_new_item(shop, type, 0, -1, info);
            if (kx) { *(short *)(kx + 0x0C) = KX_MARK; SPRINTF(kx + 0x40, "%s", kx_nm); V_PUSH(list, (void **)&kx); }
        }
        if ((type >= 15 && type <= 19) || (type >= 32 && type <= 36) || (type == 49 && (job == EW_JOB || job == HK_JOB)) || (type == 50 && job == DW_JOB)) lk_shop(shop, list, type, job, info);   /* TEST50; Test 51: the Elf Warrior's armour is the elf leader's (A_HL_EL); Battle Harness: the Dwarves' the dwarf leader's (A_HL_DAR, 50) */
    }
    if ((type == 60 || type == 61) && troop && *(i32 *)(troop + 0x4c) == 0 && *(i32 *)(troop + 0x28) == KD_CH) {   /* Kendal's KUF2 weapons, after his own */
        char *kw = eq_new_item(shop, type, 0, type == 60 ? 379 : 380, info);
        if (kw) { *(short *)(kw + 0x0C) = (short)(KW_MARK + type - 60); SPRINTF(kw + 0x40, "%s", kw_nm[type - 60]); V_PUSH(list, (void **)&kw); }
    }
}

/* ---- Encablossa army (experimental): the Encablossa creature (CharInfo 39) as hero + Encablossa troops ---- */
#ifdef KUF_ENCA
static int job_base_e(int j) { return (j >= JOB0 && j < JOB0 + NJOB) ? njobs[j - JOB0].base : j; }
/* Test 57b (USER 2026-12-17 06:16: Iddy's SINGLE PLAYER campaign crash, heroes_685556_crash_2026_12_17T2_27_3C0.mdmp + KUF_netlog-109):
   EIP 0x93516C = the CRT's %s reading address 5, from sprintf(buf, "%s: %s", troop name "Javelineers", report text) in
   K2ReportCenter::vfunction6 0x471E90 (the campaign's text reports: "<troop>: <report>"). Its report table (this+0x128) has 3 string
   ids per JOB for jobs 0-55 + row 0x38 (hero) - indexed by troop+0x1890 (0x431F00) = the job, so a new job (57-71; here the
   Javelineers, 68) read past it: id 0x6576 -> a bad text entry -> pointer 5. The campaign only (MP battles skip the reports).
   Same lookup in K2ReportCenter 0x472480. rc_job: a new job reports as its base job (the Javelineers as infantry, the High Knights
   as knights...); anything still past the table -> 0. Asm rc_jobA (0x4721A4) / rc_jobB (0x4724BC). */
KT2 __attribute__((noinline)) int rc_job(int j)
{
    j = job_base_e(j);
    return (unsigned)j <= 0x38 ? j : 0;
}
KT2 __attribute__((naked)) void rc_jobA(void)
{
    __asm__("pushl %ecx\n\tpushl %edx\n\tpushl %eax\n\tcall rc_job\n\taddl $4, %esp\n\tpopl %edx\n\tpopl %ecx\n"
            "\tmovl %eax, -0x238(%ebp)\n\tpushl $0x4721AA\n\tret");
}
KT2 __attribute__((naked)) void rc_jobB(void)
{
    __asm__("pushl %ecx\n\tpushl %edx\n\tpushl %eax\n\tcall rc_job\n\taddl $4, %esp\n\tpopl %edx\n\tpopl %ecx\n"
            "\timull $6, %eax, %eax\n\tmovl -0x20c(%ebp), %ecx\n\tpushl $0x4724C5\n\tret");
}
#ifdef KUF_ENCA
/* USER 2026-11-24 (E build: Encablossa flyers spawn too low and clip through the ground): a new troop's flying height comes from
   0x583D80(job) - 2000 for job 39 (Flyer), 0 for any job it does not know, so the E build's own Flyer job 64 flew at ground
   level (its model reaches ~490 below its centre). asm fh_job hands it the base job. */
KTEXT int fly_job(int j) { return job_base_e(j); }
#endif
#endif
#ifdef KUF_ENCA
void rn_variant(void);
#endif
static void enca_set_type(char *troop, int t)
{
    char *g = ((char *(TC*)(void*))0x4A2940)((void*)0xA75198);
    *(i32*)(troop + 0x48) = t;
    char *ji = ((char *(TC*)(void*,int))0x7A8470)(g, t);
    if (ji) *(i32*)(troop + 0x44) = *(i32*)(ji + 4);
    *(i32*)(troop + 0x3c) = ((int (TC*)(void*,int))0x4A28C0)(g, t);
    *(i32*)(troop + 0x40) = ((int (TC*)(void*,int))0x4A28E0)(g, t);
#ifdef KUF_ENCA
    /* v1.2E: soldier / leader CharInfo of the mission's own Encablossa placements (5060, Ruin, Ice Storm): job 38/40 -> 39
       C_ENCABLOSA_MONSTER, 55 -> 63 C_ENCABLOSA_INFEST, 39 Flyer -> 55 C_ENCABLOSA_FLYING_MONSTER. The E build's own jobs 61-64
       carry their soldier char in njobs (jobsold). The v58 guess (55/61/62) gave the flyer / column / big models. */
    {
        int b = job_base_e(t), ch = b == 55 ? 63 : b == 39 ? 55 : 39;
        *(i32*)(troop + 0x28) = ch; *(i32*)(troop + 0x2c) = ch; *(i32*)(troop + 0x34) = ch;
    }
#else
    *(i32*)(troop + 0x28) = 55; *(i32*)(troop + 0x2c) = 55;     /* Encablossa leader */
    /* v58: +0x34 = soldier CharInfo id (1 Infantry, 0x12 DE Fighter, 0x19 Orc Infantry from 0x6B2D10) - was human Infantry for every Enca troop.
       Guess from CharInfo order: 55/61/62 Encablossa variants, 63 Enca Infest; jobs 38 Encablossa, 39 Flyer, 40 Spitter, 55 Infested */
    *(i32*)(troop + 0x34) = t == 39 ? 61 : t == 40 ? 62 : t == 55 ? 63 : 55;
#endif
    *(i32*)(troop + 0x54) = ((int (TC*)(void*,void*))0x6AA240)((void*)0xA75198, troop);
    ((void (TC*)(void*,void*))0x6AA2B0)((void*)0xA75198, troop);
}
#ifdef KUF_ENCA
unsigned char enca_on = 1;   /* asm enca_pic: E build only */
#else
unsigned char enca_on = 0;
#endif
#ifdef KUF_ENCA
/* E build (USER: Encablossa troops are blank in the barracks): the barracks draw each soldier from UnitUVID[unit type][look] ->
   a UnitUVInfo picture (rectangle) + Data\\interface\\Body|Portrait\\<type name>_<look>_*.tga (0x81C680); only the Encablossa
   monster (39) look 1 has them (row 107). Every empty look of the Encablossa types uses row 107, and asm enca_pic its files. */
KTEXT __attribute__((noinline)) static void enca_uv(void)
{
    char *tab = *(char **)(0xA75198 + 0x5d4);
    if (!tab || !*(char **)tab) return;
    char *rows = *(char **)tab; int n = *(i32 *)(tab + 4);
    /* USER 2026-11-25 ("barracks preview still empty"): the barracks / troop-info formation draws each soldier's Body picture with
       the body rectangle of its UnitUVInfo row - row 107 (the Ancient Heart) has none (0 x 0), so nothing was drawn. A new row is
       added after the last one: row 107's portrait rectangle + a body rectangle for our 128 x 256 Body pictures (figure inside
       120 x 156 at the top, centred, feet near the bottom). The Ancient Heart (39 look 1) keeps row 107. */
    int er = 107;
    {
        char *ui = *(char **)(0xA75198 + 0x5d8);           /* UnitUVInfo {rows (0x24 each), count} */
        static int made __attribute__((section(".data"))), erow __attribute__((section(".data")));
        if (ui && *(char **)ui && *(i32 *)(ui + 4) > 107) {
            int c = *(i32 *)(ui + 4);
            if (made) er = erow;   /* Test 55c: its own row (bfb_uv appends rows after it) */
            else {
                char *o = *(char **)ui, *m = ((char *(*)(unsigned))0x8D664F)((unsigned)(c + 1) * 0x24);
                if (m) {
                    for (int i = 0; i < c * 0x24; i++) m[i] = o[i];
                    i32 *r = (i32 *)(m + c * 0x24), *a = (i32 *)(o + 107 * 0x24);
                    r[0] = c; r[1] = 100; r[2] = 84; r[3] = 50; r[4] = 42;   /* USER 2026-11-26: the heroes' portrait rectangle (lobby icon overflowed with row 107's 100 x 136) */
                    r[5] = 64; r[6] = 80; r[7] = 31; r[8] = 73;   /* USER 2026-11-26: half size (enca_pics.py body 60 x 78) */
                    *(char **)ui = m; *(i32 *)(ui + 4) = c + 1;  /* the old block is left alone */
                    made = 1; er = erow = c;
                }
            }
        }
    }
    static const unsigned char et[5] = { 39, 55, 61, 62, 63 };
    for (int i = 0; i < 5; i++) if (et[i] < n) for (int v = 0; v < 17; v++) {
        i32 *u = (i32 *)(rows + et[i] * 0x48 + 4 + v * 4);
        if (*u < 0 || (*u == 107 && !(et[i] == 39 && v == 1))) *u = er;
    }
    if (34 < n) { i32 *u = (i32 *)(rows + 34 * 0x48 + 4); if (u[1] < 0) u[1] = u[0]; }   /* E.Regnier = Regnier look 1 */
}
#endif
void enca_build(int set)
{
#ifdef KUF_ENCA
    enca_uv();
#endif
    char *prof = ((char *(*)(void))0x4372D0)();
    if (!prof || set < 0 || set > 2) return;
    char *sp = prof + 0x1dc + set * 0x3c;
    typedef void (TC *fn_add)(void*, void*, int, int, const char*, int, int);
    fn_add add = (fn_add)0x71BFE0;
#ifdef KUF_ENCA
    const int EH = 34;   /* USER 2026-11-23: the Encablossa hero is E.Regnier - Regnier (hero 34), darkened (rn_dark), blue fire */
#else
    const int EH = 39;
#endif
    *(short*)(sp + 0x20) = (short)EH;
#ifndef KUF_START_EXP
#define KUF_START_EXP 1000
#endif
    *(i32*)(sp + 0x28) = KUF_START_EXP; *(i32*)(sp + 0x2c) = KUF_START_EXP;   /* new army EXP (USER screenshot build: KUF_START_EXP) */
    add(prof, sp, EH, 0, EH == 34 ? "E.Regnier" : "Encablossa", 0, 0);
    {   /* v58: the hero record is the hero's own Leader troop - created as plain Infantry; make it an Encablossa troop */
        void *vec = sp + 0x30;
        int n = ((int (TC*)(void*))0x6B1D30)(vec);
#ifdef KUF_ENCA
        if (n >= 1) { char *t = *((char **(TC*)(void*,int))0x554050)(vec, n - 1); if (t) { enca_set_type(t, 61); *(i32*)(t + 0x28) = EH; *(i32*)(t + 0x2c) = EH; *(i32*)(t + 0x30) = 1; rn_variant(); { const char *e = "E.Regnier"; int q = 0; for (; e[q]; q++) t[q] = e[q]; t[q] = 0; } } }
#else
        if (n >= 1) { char *t = *((char **(TC*)(void*,int))0x554050)(vec, n - 1); if (t) { enca_set_type(t, 38); *(i32*)(t + 0x28) = 39; *(i32*)(t + 0x2c) = 39; } }
#endif
    }
#ifdef KUF_ENCA
    static const int types[8] = { 61, 61, 62, 63, 61, 62, 63, 64 };   /* v1.2E: brood x3, spitter x2, infested x2, flyer */
#else
    static const int types[8] = { 38, 38, 40, 39, 40, 39, 55, 38 };
#endif
    char nm[24];
    for (int i = 0; i < 8; i++) {
        int lvl = ((int (*)(int))0x437F90)(6) + 4;
        SPRINTF(nm, "Enca %d", i + 1);
        add(prof, sp, 0x38, lvl, nm, 0, i + 1);
        void *vec = sp + 0x30;
        int n = ((int (TC*)(void*))0x6B1D30)(vec);
        if (n < 1) continue;
        char *t = *((char **(TC*)(void*,int))0x554050)(vec, n - 1);
        if (t) enca_set_type(t, types[i]);
    }
    *(short*)(sp + 0x20) = 39;
#ifdef KUF_ENCA
    {   /* USER 2026-11-25 ("the encablossa army always starts with 0 exp"): the game's own new-army code (0x71A7C0, end) copies the
           army EXP into the hero's troop (+0x4c == 0) as a float at +0x50 - that is what the barracks shows and spends */
        void *vec = sp + 0x30; int n = ((int (TC*)(void*))0x6B1D30)(vec);
        for (int i = 0; i < n; i++) { char *t = *((char **(TC*)(void*,int))0x554050)(vec, i); if (t && !*(i32 *)(t + 0x4c)) *(float *)(t + 0x50) = (float)*(i32 *)(sp + 0x28); }
    }
#endif
}

/* ---- v54 co-op: upgrade basic jobs for missions after a campaign's first (user rule: Infantry->Knight, Archer->Longbow, Sapper->Pyrotech) ---- */
static int up_job(int t)
{
    switch (t) {
    case 2:  return 5;    /* Infantry -> Knight */
    case 0:  return 1;    /* Archer -> Longbow */
    case 10: return 11;   /* Sappers -> Pyrotech */
    case 7:  return 8;    /* Cavalry -> Heavy Cavalry */
    case 20: return 21;   /* Dark Fighter -> Dark Knight */
    case 23: return 27;   /* Orc Infantry -> Orc Heavy Infantry */
    case 24: return 25;   /* Orc Riders -> Orc Heavy Rider */
    default: return t;
    }
}
static void set_job(char *troop, int t)
{
    char *g = ((char *(TC*)(void*))0x4A2940)((void*)0xA75198);
    *(i32*)(troop + 0x48) = t;
    char *ji = ((char *(TC*)(void*,int))0x7A8470)(g, t);
    if (ji) *(i32*)(troop + 0x44) = *(i32*)(ji + 4);
    *(i32*)(troop + 0x3c) = ((int (TC*)(void*,int))0x4A28C0)(g, t);
    *(i32*)(troop + 0x40) = ((int (TC*)(void*,int))0x4A28E0)(g, t);
    *(i32*)(troop + 0x54) = ((int (TC*)(void*,void*))0x6AA240)((void*)0xA75198, troop);
    ((void (TC*)(void*,void*))0x6AA2B0)((void*)0xA75198, troop);
}
void coop_upgrade(int set)
{
    if (set >= 0) return;   /* TEST16 (USER 2026-11-14): upgrades now follow the troop's level (up_lv in coop_level / the stage) */
    char *prof = ((char *(*)(void))0x4372D0)();
    if (!prof || set < 0 || set > 2) return;
    void *vec = prof + 0x1dc + set * 0x3c + 0x30;
    int n = ((int (TC*)(void*))0x6B1D30)(vec);
    for (int i = 1; i < n; i++) {                 /* record 0 is the hero */
        char *t = *((char **(TC*)(void*,int))0x554050)(vec, i);
        if (!t) continue;
        int j = *(i32*)(t + 0x48), u = up_job(j);
        if (u != j) set_job(t, u);
    }
}

/* ---- v54 co-op army layout: mission scripts call player troops by position (stage placements +0x5a) ----
   Ellen 2 #1 archers, Ellen 8 #3 sappers, Leinhart 1 #1 DE archers #2 orc axemen, Leinhart 6 #4 orc sappers,
   Cirith 1 #1 knights #2 archers #3 orc axemen. Troops 1..8 (record 0 = hero). Job ids = TroopInfo order. */
#include "crusfix_tab.h"   /* TEST41: Crusaders placements put back (scripts/crus_fix_table.py) */
static const unsigned char lay_human[8] = { 0, 2, 10, 3, 7, 2, 0, 3 };     /* Archer Infantry Sappers Spearmen Cavalry Infantry Archer Spearmen */
static const unsigned char lay_orc[8]   = { 23, 26, 24, 28, 23, 26, 24, 28 }; /* Orc Inf, Axemen, Riders, Sapper */
static const unsigned char lay_dark[8]  = { 18, 26, 20, 28, 22, 20, 18, 23 }; /* D.Archers, Orc Axemen, D.Fighter, Orc Sapper, D.Cavalry ... */
static const unsigned char lay_cirith[8]= { 21, 18, 26, 28, 20, 18, 26, 22 }; /* D.Knight, D.Archers, Orc Axemen, Orc Sapper ... */
static int job_base(int j);
static int job_leader(int t) { t = job_base(t); return (t >= 23 && t <= 30) ? 0x39 : (t >= 18 && t <= 22) ? 0x3A : 0x38; }
void coop_army(int set, int hero)
{
    char *prof = ((char *(*)(void))0x4372D0)();
    if (!prof || set < 0 || set > 2) return;
    const unsigned char *lay = hero == 26 ? lay_orc : hero == 38 ? lay_cirith : (hero == 44 || hero == 35 || hero == 43 || hero == 34) ? lay_dark : lay_human;   /* v79: + Lucretia 43, Regnier 34 */
    void *vec = prof + 0x1dc + set * 0x3c + 0x30;
    int n = ((int (TC*)(void*))0x6B1D30)(vec);
    for (int i = 1; i < n && i <= 8; i++) {
        char *t = *((char **(TC*)(void*,int))0x554050)(vec, i);
        if (!t) continue;
        int j = lay[i - 1], ld = job_leader(j);
        *(i32*)(t + 0x28) = ld; *(i32*)(t + 0x2c) = ld;
        set_job(t, j);
    }
}

/* ---- v55 user rule: Scout takes 1 skill slot (was 3), so leader troops can add Holy etc. Skill table: [G+0x5ac] -> {begin,end},
   records 0x168 bytes, +0 id (5 = Scouting), +0x164 u16 slots (getter 0x6b6d20), +0x166 u16 max level (0x707450). Matches its own description text. ---- */
void look_sync(void);
void jobs_inject(void);
void ally_tick(void);
void skill_fix(void)
{
    look_sync();
    jobs_inject();
    ally_tick();   /* solo-Invasion ally AI (ally.c) - in the main build since Test 59 (USER 2026-12-18) */
    char *o = *(char **)(0xA75198 + 0x5ac);
    if (!o) return;
    char *b = *(char **)o, *e = *(char **)(o + 4);
    if (!b || e <= b) return;
    int n = (int)((e - b) / 0x168);
    for (int i = 0; i < n && i < 64; i++) {
        char *r = b + i * 0x168;
        if (*(i32*)r == 5 && *(short*)(r + 0x164) > 1) *(short*)(r + 0x164) = 1;
    }
    if (n > 5 && *(short*)(b + 5 * 0x168 + 0x164) > 1) *(short*)(b + 5 * 0x168 + 0x164) = 1;   /* getter 0x6b6d20 indexes by id */
}

/* v56: replaces 0x726210 (troop used-slot total). Troop skill entries +0x70+i*6: id, level, cached slot cost. Scout cached as 3 -> 1. */
int troop_slots(char *t)
{
    int n = *(int *)(t + 0x508), sum = 0;
    for (int i = 0; i < n && i < 8; i++) {
        short *e = (short *)(t + 0x70 + i * 6);
        if (e[0] == 5 && e[2] > 1) e[2] = 1;
        if (e[2] == -1) continue;
        sum += e[2];
    }
    return sum;
}

/* v57: Learn list for human Leaders (troop+0x34 == 1, hero unit +0x4c == 0): the game's list plus Holy (skill 11). List = {begin,end} of int ids. */
/* Leader char (troop+0x28) -> human army per MP builder 0x71A7C0 switch: Gerald 32, Ellen 33, Rupert 36, Kendal 37, Walter 68 (Leinhart 44 = dark elf army) */
int human_leader(int c) { return c == 32 || c == 33 || c == 36 || c == 37 || c == 68 || c == TH_CH; }   /* + Thane (Rupert's class) */
/* v100q (USER: Leinhart, Morene, Regnier, Cirith, Urukubarr, Lucretia have a free slot but nothing to learn): magic per hero =
   the magic the game's own stages give that hero (8 Fire, 9 Lightning, 10 Ice, 12 Earth, 13 Curse). */
static const signed char *spell_set(int c)
{
    switch (c) {
    case 26: return (const signed char *)"\x08";              /* Urukubarr: Fire */
    case 34: return (const signed char *)"\x08";              /* Regnier: Fire */
    case 35: return (const signed char *)"\x08\x0a\x0d";      /* Morene: Fire, Ice, Curse */
    case 38: return (const signed char *)"\x08\x09\x0c";      /* Cirith: Fire, Lightning, Earth */
    case 43: return (const signed char *)"\x08\x09\x0a";      /* Lucretia: Fire, Lightning, Ice */
    case 44: return (const signed char *)"\x09";              /* Leinhart: Lightning */
    }
    return 0;
}
/* TEST42 (USER: "as far as the d.elf goes give them the ability to learn taming"): troops led by the Dark Elf Leader (char 58,
   LeaderGeneration row 'Dark Elf Leader': Melee, Ranged, Riding, Frontal, magic - no Taming) may also learn Taming (7). */
int leader_learns(int c) { return human_leader(c) || spell_set(c) != 0; }
KTEXT __attribute__((noinline)) static int orc_lead(int c)   /* Test 55g: Orc Leader 57, Regnier 34, Urukubarr 26 (bit test: no jump table) */
{
    unsigned d = (unsigned)(c - 26);
    return d < 32 && ((1u << d) & ((1u << 0) | (1u << 8) | (1u << 31)));
}
static int ll_arr[32];
static int *ll_vec[2];
void *learn_list_c(char *troop, int **list)
{
    if (!troop) return list;
    int c = *(int *)(troop + 0x28);
    const signed char *add;
    int drop1 = -1, drop2 = -1;
    if (*(int *)(troop + 0x4c) != 0) {
        int j = *(int *)(troop + 0x48);
        /* Test 58 (USER 2026-12-17: the Elf Rangers have the blue Tree of Healing, "they also need holy being removed as a magic skill
           to choose from limiting them to the base four elements Fire, Lightning, Earth, Ice"): an Elf Ranger troop's list = its
           leader's without Holy (11) and Curse (13), plus the four elements (8 Fire, 9 Lightning, 10 Ice, 12 Earth) */
        if (j == 65) { add = (const signed char *)"\x08\x09\x0a\x0c"; drop1 = 11; drop2 = 13; }
        else if (c == 58) add = (const signed char *)"\x07";                               /* TEST42: Dark Elf troops + Taming */
        /* Test 55g (USER 2026-12-16: "its fine to give orc ranged since the sand stalkers would be the only unit to utilise
           it"): troops led by the Orc Leader (57), Regnier (34) or Urukubarr (26) may learn Ranged (1) - the Sand-Stalkers
           (job 66) need Ranged 10 and orc troops had no way to learn it */
        else if (orc_lead(c)) add = (const signed char *)"\x01";
#ifdef KUF_ENCA
        /* E build (USER 2026-11-25: Encablossa troops could only learn Melee): Brood 61 and Infested 63 + Frontal (Infested) and
           magic; Spitter 62 Ranged + magic; Flyer 64 Riding (like the other flyers' extra skill). Magic = Fire, Lightning, Ice,
           Earth, Curse (no Holy). */
        else if (j == 61) add = (const signed char *)"\x08\x09\x0a\x0c\x0d";
        else if (j == 62) add = (const signed char *)"\x01\x08\x09\x0a\x0c\x0d";
        else if (j == 63) add = (const signed char *)"\x02\x08\x09\x0a\x0c\x0d";
        else if (j == 64) add = (const signed char *)"\x03";
#endif
        else return list;
    }
    /* Test 58 (USER 2026-12-17: "because you forced Holy onto his skill sheet he couldn't choose the dwarves as a troop (since they need
       frontal)"): Thane (74) has no LeaderGeneration row, so the game gave him no list and v57 added Holy - Holy was all he could
       learn. Now Rupert's row (36: Melee, Ranged, Frontal, Gunpowder, Fire, Lightning, Ice, Holy, Earth). USER 10:49: "keep Holy as
       available but its an either or for the player using Thane - they can either learn holy or frontal so they have choice over
       whether they decide on paladins or choose dwarves": knowing Holy (11) -> no Frontal (2) offered, knowing Frontal -> no Holy. */
    else if (c == TH_CH) {
        int **rl = ((int **(TC *)(void *, int))0x7AA4F0)(((void *(TC *)(void *))0x4C7EE0)((void *)0xA75198), 36);
        if (rl) list = rl;   /* 58h: no Rupert row -> keep the game's own list (plus Frontal / Holy below) */
        /* 58h (USER 22:18: "iddys thane didnt have holy learned only melee and scout frontal does not show up as a skill he can
           learn - you added ranged to orcs why cant you add frontal to thane?"): Rupert's row did not bring Frontal onto the list.
           Frontal (2) and Holy (11) are added outright, as Ranged for the orc leaders (the either / or check stays at learning). */
        add = (const signed char *)"\x02\x0b";
        /* Test 58b (USER 17:34: "Thane was still unable to learn frontal to pick the dwarves"): with Holy known, Frontal was simply
           missing from the list - no hint why. Both stay listed now; learning the other one is refused with a message
           (th_cfchk / th_cfmsg at the slot check 0x6F7DB0 and its warning 0x6FAD3F). */
    }
    else { if (!leader_learns(c)) return list; add = human_leader(c) ? (const signed char *)"\x0b" : spell_set(c); }
    int n = 0;
    /* list may be NULL: the game has no learn list for some Leader chars (Gerald's army) */
    if (list) for (int *p = list[0]; p && p < list[1] && n < 24; p++) if (*p != drop1 && *p != drop2) ll_arr[n++] = *p;
    for (; add && *add && n < 31; add++) {
        int has = 0;
        for (int i = 0; i < n; i++) if (ll_arr[i] == *add) has = 1;
        if (!has) ll_arr[n++] = *add;
    }
    ll_vec[0] = ll_arr; ll_vec[1] = ll_arr + n;
    return ll_vec;
}

/* ---- v59d: armour look tier. Stage placements give each troop a look tier (placement +0x196 -> troop +0x38): Walter 3's
   Patriarch Paladins use 2, Walter's own use 0; Knights up to 3, orc troops up to 5. Cosmetic armour items carry the
   tier as their grade (+0x0A: 0 Improved, 1 Enhanced, 2 Master's); copy it to the troop that wears one. ---- */
static int is_armour(int t)
{
    return (t >= 15 && t <= 19) || (t >= 32 && t <= 36);   /* troop armour only; leader/hero armour left alone */
}
/* v1.5: soldiers of jobs 56-60 made before their own equipment rows still hold the base job's items (Knight sword on Elf
   Warriors, orc axe on Ogres...). Swap any item the job's row does not allow for the row's default, cosmetic like the rest
   (level 1, no bonuses). Item layout as the reset at 0x4B9F10. Item k of the troop = page k (0x6B6E10: slot0, slot1, armour min). */
KTEXT __attribute__((noinline)) static int njeq_ok(const signed char *e, int k, int ty)
{
    if (ty < 0) return 1;   /* Test 58g: an empty item (job change, USER 21:50) - the battle gives the job its own equipment */
    if (k == 0) return ty == e[0];
    if (k == 1) return ty == e[1] || (ty >= 0 && (ty == e[2] || ty == e[3]));
    return e[4] < 0 ? ty < 0 : ty >= e[4] && ty <= e[5];
}
KTEXT __attribute__((noinline)) static void njeq_set(char *it, int ty)
{
    *(i32*)(it + 0x04) = ty;
    *(short*)(it + 0x08) = 1; *(short*)(it + 0x0A) = 0; *(short*)(it + 0x0C) = 0; *(short*)(it + 0x0E) = -1;
    *(i32*)(it + 0x10) = 0;
    *(i32*)(it + 0x14) = -1; *(i32*)(it + 0x18) = -1; *(i32*)(it + 0x1C) = -1; *(i32*)(it + 0x24) = -1;
    *(i32*)(it + 0x20) = 0; *(i32*)(it + 0x28) = 0; *(i32*)(it + 0x2C) = -1; *(i32*)(it + 0x34) = -1;
    *(i32*)(it + 0x30) = 0; *(i32*)(it + 0x38) = 0; *(i32*)(it + 0x3C) = 1;
    it[0x40] = 0;
    if (ty < 0 || !eq_init()) return;
    u32 *ml = (u32*)eq_world[0x1F8/4];
    if (ml && (u32)ty < ml[0] && ml[1] && ((i32*)ml[1])[ty * 2] > 0)
        *(short*)(it + 0x0E) = (short)((i32*)((i32*)ml[1])[ty * 2 + 1])[1];   /* first look of the type */
    void *tblo = *(void**)(GDATA + 0x5B4);
    if (tblo && *(void**)tblo && eq_bld[0x24/4]) ITEM_NAME((void*)eq_bld[0x24/4], it, (char*)*(void**)tblo + ty * 0x12C);
}
KTEXT __attribute__((noinline)) static void njeq_fix(char *t)
{
    int job = *(i32*)(t + 0x48);
    if (job < JOB0 || job >= JOB0 + NJOB || njob_eq[job - JOB0][0] == -2) return;
    const signed char *e = njob_eq[job - JOB0];
    for (int k = 0; k < 3; k++) {
        char *it = t + 0x88 + k * 0xc0;
        int ty = *(i32*)(it + 4);
        if (!njeq_ok(e, k, ty)) njeq_set(it, k == 0 ? e[0] : k == 1 ? e[1] : e[4]);
    }
}
/* Test 58 (USER 2026-12-17 09:36: "when players select a new job/troop if they have equipment already chosen ... those items are
   still equipped on the new troop ... the weapon model still equipped shows up sometimes replacing their default model ... when a
   new troop or job change is chosen - it wipes/restores their equipment to none equipped or their chosen troops default"): the job
   change K2MenuTrpInfoAndBrck 0x702F30 (from ValidateJobChange's caller 0x6FA579) writes the new job (entry +0x48) at 0x702FDC and
   keeps every item. In the MULTIPLAYER Barracks (0xAE1BF1 set - equipment is cosmetic there; the campaign's real items are left
   alone) jc_reset now puts the new job's defaults in: items 0-2 = its WorldMap_TroopInfo row (0x6B6D70 -> 0x7A8DD0: slot 0, slot 1,
   armour min) at variant 0 / the type's first look, level 1 (njeq_set, as the v1.5 job fix); items 3-5 back to variant 0 / first
   look of their own type; look (+0x38) 0 (nj_map / look_sync then give the elf / dwarf / High Knight jobs their own first look).
   Asm jc_job at 0x702FD9 (after `mov eax,[ebp+8]; mov [edx+0x48],eax`). */
/* Test 58b (USER 2026-12-17 17:21: "the equipment reset didn't work ... looks/swords/shields are staying on the troop regardless of
   job switch"; High Knights with the Elf Warrior's shield): 0xAE1BF1 is only set once a network battle is started, so in the
   multiplayer Barracks (Custom armies: Multiplayer > Troops > Manage a Troop) the reset never ran. A custom army now = that flag, OR
   the game in the custom set-up states 0x3E / 0x3F (GameApp [0xA75180] +0x7C), OR the Barracks' troop vector (menu +0x4C0) being
   one of the profile's three custom armies (0x4372D0() +0x1DC + slot * 0x3C + 0x30, as look_sync). The campaign's Barracks is none. */
KT2 __attribute__((noinline, used)) int jc_custom(char *menu)
{
    if (*(volatile unsigned char *)0xAE1BF1) return 1;
    char *app = *(char **)0xA75180;
    if (app) { int st = *(i32 *)(app + 0x7c); if (st == 0x3e || st == 0x3f) return 2; }
    char *prof = ((char *(*)(void))0x4372D0)();
    if (prof && menu) {
        char *v = *(char **)(menu + 0x4c0);
        for (int s = 0; s < 3; s++) if (v == prof + 0x1dc + s * 0x3c + 0x30) return 3;
    }
    return 0;
}
/* Test 58g (USER 2026-12-17 21:50: "whenever choosing a new job or resetting a troop it needs to remove currently equipped equipment
   so they have nothing equpped ( they don't need anything equipped unless its to change look as it would always load the jobs
   default equipment anyway)"): the job change now EMPTIES the items (the game's empty item, as its item reset 0x4B9F10: type -1)
   instead of putting the new job's defaults in. Items 0-2 (+0x88, record +0x5C) are the leader's - on a hero's own troop (+0x4c == 0)
   the HERO's weapons (Walter 96 / 97 / 98), kept; items 3-5 (+0x2C8, record +0x1A0) the soldiers'. Look 0. njeq_ok accepts an empty
   item, so njeq_fix (look_sync) no longer fills the new jobs' empty items with their defaults. */
KT2 __attribute__((noinline, used)) void jc_reset(char *t, int job, char *menu)
{
    (void)job;
    if (!t || !jc_custom(menu)) return;
    int hero = !*(i32 *)(t + 0x4c);
    for (int k = hero ? 3 : 0; k < 6; k++) njeq_set(t + (k < 3 ? 0x88 + k * 0xc0 : 0x2c8 + (k - 3) * 0xc0), -1);
    *(i32 *)(t + 0x38) = 0;
}
KT2 __attribute__((naked, used)) void jc_job(void)
{
    __asm__("movl 8(%ebp), %eax\n\tmovl %eax, 0x48(%edx)\n"
            "\tpushal\n\tpushl -0x150(%ebp)\n\tpushl %eax\n\tpushl %edx\n\tcall jc_reset\n\taddl $12, %esp\n\tpopal\n"   /* 58b: + the menu */
            "\tpushl $0x702FDF\n\tret");
}
KTEXT void look_sync(void)
{
    ea_variants();   /* Test 51: the elf looks exist before any army screen draws a troop in them */
    char *prof = ((char *(*)(void))0x4372D0)();
    if (!prof) return;
    for (int s = 0; s < 3; s++) {
        void *vec = prof + 0x1dc + s * 0x3c + 0x30;
        int n = ((int (TC*)(void*))0x6B1D30)(vec);
        for (int i = 0; i < n && i < 16; i++) {
            char **pp = ((char **(TC*)(void*,int))0x554050)(vec, i);
            char *t = pp ? *pp : 0;
            if (!t) continue;
            njeq_fix(t);
            for (int k = 0; k < 6; k++) {
                char *it = t + (k < 3 ? 0x88 + k * 0xc0 : 0x2c8 + (k - 3) * 0xc0);
                int ty = *(i32*)(it + 4);
                short g = *(short*)(it + 0x0A);
                int jb = *(i32*)(t + 0x48);
                int own = (ty == 49 && (jb == EW_JOB || jb == HK_JOB)) || (ty == 50 && jb == DW_JOB);   /* the leader-type armour these jobs wear */
                /* Test 51: Elf Warrior armour A_HL_EL; Battle Harness: Dwarf armour A_HL_DAR - troop items (0-2) only, so the officer's plain
                   armour of the same type does not reset the look. 58h (USER 22:17, Iddy: "picked the gold armor for the high knights they
                   still came out blue", "the dwarves had the battle harness equipped" - their army said look 3 / 0): + the Arein High
                   Knights' (the shop offered it, nothing applied it); and a LOOK item on the officer's armour page (items 3-5 - the shop
                   offers them there too) counts as well when the troop's own page has none. */
                int arm = is_armour(ty) || (own && (k < 3 || (lk_code(it) >= 0 && lk_code(t + 0x88 + (k - 3) * 0xc0) < 0)));
                if (arm && lk_sync(t, it)) {   /* TEST50: officer look item - also undo an old special look */
                    int job = *(i32*)(t + 0x48);
                    if (spec_char(*(i32*)(t + 0x34)) && job >= 0 && job < 36) *(i32*)(t + 0x34) = *(i32*)(0xA4A120 + job * 12);
                    if (*(i32*)(t + 0x4c) && spec_char(*(i32*)(t + 0x28)) && job >= 0 && job < 36) { int l = job_leader(job); *(i32*)(t + 0x28) = l; *(i32*)(t + 0x2c) = l; *(i32*)(t + 0x30) = 0; }
                } else if (arm && g >= 0 && g <= 2) {
                    int job = *(i32*)(t + 0x48);
                    const struct eq_sp *sp = 0;   /* v93d: special looks removed (USER: real jobs now, no duplicate troops) */
                    if (sp && g == 2) {
                        /* v65: Ogre = CharInfo 26, whose variation 0 is Urukubarr himself; 1-3 are the coloured ogre
                           officers (campaign 2000/2030/3010.stg). Soldiers get 1-3 by troop slot, the leader the next colour. */
                        int ogre = sp->ch == 26, sv = ogre ? 1 + i % 3 : 0;
                        *(i32*)(t + 0x38) = sv; *(i32*)(t + 0x34) = sp->ch;
                        if (*(i32*)(t + 0x4c)) { *(i32*)(t + 0x28) = sp->ch; *(i32*)(t + 0x2c) = sp->ch; *(i32*)(t + 0x30) = ogre ? 1 + (i + 1) % 3 : 0; }
                    } else {
                        /* v93d: a grade the job has no look for (old special look on Knight etc.) -> look 0 */
                        unsigned ok = (job >= 0 && job < 64 ? eq_tiers[job] : (job == 69 || job == 70) ? eq_tier(job) : 1) | (job == 6 ? 2 : 0) | 1;   /* Test 55: + Spellswords, Sergeant Spearmen */
                        *(i32*)(t + 0x38) = (ok >> g) & 1 ? g : 0;
                        /* not a special look: undo one (soldier char back to the job's own, table 0xA4A120; normal leader).
                           Jobs 56+ have these characters as their own soldiers - leave them. */
                        if (spec_char(*(i32*)(t + 0x34)) && job >= 0 && job < 36) *(i32*)(t + 0x34) = *(i32*)(0xA4A120 + job * 12);
                        if (*(i32*)(t + 0x4c) && spec_char(*(i32*)(t + 0x28)) && job >= 0 && job < 36) { int l = job_leader(job); *(i32*)(t + 0x28) = l; *(i32*)(t + 0x2c) = l; *(i32*)(t + 0x30) = 0; }
                    }
                }
            }
            *(i32 *)(t + 0x38) = nj_map(*(i32 *)(t + 0x48), *(i32 *)(t + 0x38));   /* Test 51: Elf Archer / Elf Warrior looks */
            if (*(i32 *)(t + 0x4c) == 0 && *(i32 *)(t + 0x28) == KD_CH) {   /* Kendal's KUF2 look: his worn armour decides his look */
                int kx = 0;
                for (int k = 0; k < 6; k++) {
                    char *it = t + (k < 3 ? 0x88 + k * 0xc0 : 0x2c8 + (k - 3) * 0xc0);
                    if (*(i32 *)(it + 4) == KD_ARM && *(short *)(it + 0x0C) == KX_MARK) kx = 1;
                }
                if (*(i32 *)(t + 0x30) != kx) { *(i32 *)(t + 0x30) = kx; ls_log("Kendal: look %d (armour %s)", kx, (int)(kx ? kx_nm : "his own"), 0, 0); }
            }
        }
    }
}

/* v62: Hero Battle heroes at level 50 (user): the hero record (set's first troop) gets Melee 50. Level = sum of skill levels
   (0x6AA240), HP etc. refreshed by 0x6AA2B0. Skill entries +0x70+i*6 {id, level, slots}, count +0x508; Melee = id 0. */
void hb_level(int set)
{
    char *prof = ((char *(*)(void))0x4372D0)();
    if (!prof || set < 0 || set > 2) return;
    void *vec = prof + 0x1dc + set * 0x3c + 0x30;
    if (((int (TC*)(void*))0x6B1D30)(vec) < 1) return;
    char **pp = ((char **(TC*)(void*,int))0x554050)(vec, 0);
    char *t = pp ? *pp : 0;
    if (!t) return;
    /* v69e: level = sum of skill levels (Keaton: 51 because the hero also has Scout 1) - Melee fills the rest up to 50 */
    int n = *(int *)(t + 0x508), done = 0, other = 0;
    for (int i = 0; i < n && i < 8; i++) { short *e = (short *)(t + 0x70 + i * 6); if (e[0] != 0) other += e[1]; }
    int mel = 50 - other; if (mel < 1) mel = 1;
    for (int i = 0; i < n && i < 8; i++) {
        short *e = (short *)(t + 0x70 + i * 6);
        if (e[0] == 0) { e[1] = (short)mel; done = 1; }
    }
    if (!done) ((void (TC*)(void*, int, int, int))0x725EB0)(t, 0, mel, 1);
    *(i32*)(t + 0x54) = ((int (TC*)(void*,void*))0x6AA240)((void*)0xA75198, t);
    ((void (TC*)(void*,void*))0x6AA2B0)((void*)0xA75198, t);
}

/* v83: co-op army level per mission (coop_lvtab from make_kuf COOP_CURVE). Troop level = sum of its skill levels (0x6AA240,
   capped 99), so scale every skill by target/sum (each >= 1, <= the skill's max level, SkillInfo +0x166), then recompute
   level (+0x54) and stats (0x6AA2B0) as hb_level does. Hero gets +2. The army is the temporary co-op army (mp_save/restore). */
static int skill_max(int id)
{
    char *o = *(char **)(0xA75198 + 0x5ac);
    (void)id; (void)o;
    return 99;                                     /* v91 USER: every skill can reach 99 in Heroes */
}
static void scale_troop(char *t, int target)
{
    int n = *(int *)(t + 0x508), sum = 0, cnt = 0;
    if (n > 8) n = 8;
    for (int i = 0; i < n; i++) { short *e = (short *)(t + 0x70 + i * 6); if (e[0] >= 0 && e[1] > 0) { sum += e[1]; cnt++; } }
    if (cnt == 0 || sum <= 0) return;
    if (target < cnt) target = cnt;
    int tot = 0;
    for (int i = 0; i < n; i++) {
        short *e = (short *)(t + 0x70 + i * 6);
        if (e[0] < 0 || e[1] <= 0) continue;
        int v = e[1] * target / sum, mx = skill_max(e[0]);
        if (v < 1) v = 1; if (v > mx) v = mx;
        e[1] = (short)v; tot += v;
    }
    for (int pass = 0; pass < 200 && tot != target; pass++) {      /* fix rounding: spread the difference one level at a time */
        int moved = 0;
        for (int i = 0; i < n && tot != target; i++) {
            short *e = (short *)(t + 0x70 + i * 6);
            if (e[0] < 0 || e[1] <= 0) continue;
            if (tot < target && e[1] < skill_max(e[0])) { e[1]++; tot++; moved = 1; }
            else if (tot > target && e[1] > 1) { e[1]--; tot--; moved = 1; }
        }
        if (!moved) break;
    }
    *(i32*)(t + 0x54) = ((int (TC*)(void*,void*))0x6AA240)((void*)0xA75198, t);
    ((void (TC*)(void*,void*))0x6AA2B0)((void*)0xA75198, t);
}
int coop_tgt_lv(int idx);
static int up_lv(int j, int lv);
static int coop_looks(u32 map, u32 cnt);
void coop_level(int set, int idx)
{
    char *prof = ((char *(*)(void))0x4372D0)();
    if (!prof || set < 0 || set > 2 || idx < 0 || idx >= COOP_N) return;
    int lv = coop_tgt_lv(idx);     /* TEST16: Crusaders missions - from the mission's enemy levels */
    void *vec = prof + 0x1dc + set * 0x3c + 0x30;
    int n = ((int (TC*)(void*))0x6B1D30)(vec);
    for (int i = 0; i < n && i <= 8; i++) {
        char **pp = ((char **(TC*)(void*,int))0x554050)(vec, i);
        char *t = pp ? *pp : 0;
        if (t && i > 0) { int j = *(i32 *)(t + 0x48), u = up_lv(j, lv); if (u != j) set_job(t, u); }   /* TEST16 */
        if (t) scale_troop(t, i == 0 ? lv + 2 : lv);
    }
}

/* ---- v93: custom jobs 56-60 (Dwarf, Elf Warrior, Dark Elf Guard, Lich, Ogre) - definitions in jobs.inc (scripts/jobs_gen.py).
   The job tables are SOX files with one row per job id. sox_fopen (hooked at the two fopen calls of the SOX openers 0x7AE071 /
   0x7AE143) reads TroopInfo, JobInfo, AbilityByJob, WorldMap_TroopInfo and the TroopInfo/WorldMap_TroopInfo language files,
   appends rows 56.. (copies of each new job's base job with its own stats, tree place, requirements, name, description and
   icon token) into %TEMP%\kufmp_<name> and opens that instead - whatever SOX files are installed (community patch) are kept.
   Exe tables with fixed 56 entries are moved or mapped in kuf.asm: soldier table 0xA4A120 -> jobsold, voice table 0xA4F790 ->
   voicetab, race 0x583500 / troop type 0x583F60 / icon UVID 0x6E19F0 map a new id to its base, tree 0x6E17AF adds the new ids.
   Icons: blitted into Font2.dds when it is read (tex_fix, 0x87D6FA), UV ids 600.. (uv_setup) and inline tokens (sfont_reg). */
typedef void *(*fn_fopen)(const char *, const char *);
#define C_FOPEN ((fn_fopen)0x920B8E)
typedef u32 (*fn_fread)(void *, u32, u32, void *);
#define C_FREAD ((fn_fread)0x91E4DB)
typedef int (*fn_fclose)(void *);
#define C_FCLOSE ((fn_fclose)0x91D8BA)
typedef void *(__attribute__((stdcall)) *fn_gmh2)(const char *);
typedef void *(__attribute__((stdcall)) *fn_gpa2)(void *, const char *);
typedef u32 (__attribute__((stdcall)) *fn_gtp)(u32, char *);
typedef int (__attribute__((stdcall)) *fn_wf)(void *, const void *, u32, u32 *, void *);
typedef void *(__attribute__((stdcall)) *fn_cf)(const char *, u32, u32, void *, u32, u32, void *);
typedef int (__attribute__((stdcall)) *fn_ch)(void *);
int juv[NJOB] = JUV_INIT;   /* icon UV id per new job (base icon until placed) */
static unsigned char jplaced[NJOB];
static int jobs_rows;                                   /* set when TroopInfo got the new rows */
static int lc(int c) { return (c >= 'A' && c <= 'Z') ? c + 32 : c; }
static int ieq(const char *a, const char *b) { while (*a && lc(*a) == lc(*b)) { a++; b++; } return !*a && !*b; }
static const char *base_name(const char *p) { const char *b = p; for (; *p; p++) if (*p == '\\' || *p == '/') b = p + 1; return b; }
static int sox_kind(const char *path)
{
    const char *b = base_name(path);
    if (lc(b[0]) == 'l' && lc(b[1]) == 'i' && lc(b[2]) == 'v' && lc(b[3]) == 'e' && b[4] == '_') b += 5;
    if (ieq(b, "troopinfo.sox")) return 'T';
    if (ieq(b, "jobinfo.sox")) return 'J';
    if (ieq(b, "abilitybyjob.sox")) return 'A';
    if (ieq(b, "worldmap_troopinfo.sox")) return 'W';
    if (ieq(b, "abilityinfo.sox")) return 'I';                 /* v1.3 Fire at Will (abil_fopen) */
    if (ieq(b, "charinfo.sox")) return 'C';                    /* Test 53: new characters 69.. (ch_fopen) */
    if (ieq(b, "unituvid.sox")) return 'U';
    if (ieq(b, "worldmap_charinfo.sox")) return 'K';
    int n = strlen_(b);
    if (n == 16 && b[8] == '_') { char t[12]; for (int i = 0; i < 9; i++) t[i] = b[i]; t[9] = 0; if (ieq(t, "charinfo_")) return 'H'; }
    if (n == 17 && lc(b[0]) == 't' && b[9] == '_') { char t[16]; for (int i = 0; i < 10; i++) t[i] = b[i]; t[10] = 0; if (ieq(t, "troopinfo_")) return 'L'; }
    if (n == 19 && b[11] == '_') { char t[16]; for (int i = 0; i < 12; i++) t[i] = b[i]; t[12] = 0; if (ieq(t, "abilityinfo_")) return 'N'; }
    if (n == 26 && b[18] == '_') { char t[24]; for (int i = 0; i < 19; i++) t[i] = b[i]; t[19] = 0; if (ieq(t, "worldmap_troopinfo_")) return 'M'; }
    return 0;
}
static int sox_str(const unsigned char *p) { short n = *(const short *)p; return 2 + (n > 0 ? n : 0); }
static int row_len(int k, const unsigned char *p)
{
    switch (k) {
    case 'T': return 148;
    case 'A': return 24;
    case 'W': return 28;
    case 'J': { int l = 68; l += sox_str(p + l); l += sox_str(p + l); return l; }
    case 'L': return 4 + sox_str(p + 4);
    case 'M': { int l = 4; l += sox_str(p + l); l += sox_str(p + l); return l; }
    }
    return 0;
}
static unsigned char *put_str(unsigned char *o, const char *s) { int n = strlen_(s); *(short *)o = (short)n; for (int i = 0; i < n; i++) o[2 + i] = s[i]; return o + 2 + n; }
/* Test 64i (USER 2026-12-20 10:55 / 11:46, Nokinsu's page-heap dump heroes_685556_crash_2026_12_20T11_44_48C0: every player crashed
   the moment Troop Battle / Hero Battle was clicked - those menus reload the tables, and WorldMap_TroopInfo_<LANG>'s loader
   (FUN_007a8af0) reads each row's texts into FIXED fields of a 0x140-byte record: name 0x40, description 0x100 (fread of the
   stored length, then a 0 after it; no check). 64g's Scorpion Catapult description was 258 characters - the fread ran 2 bytes
   past the last record, off the end of the table's heap block (0xC0000374 heap corruption, no dump). put_strn: at most max
   characters (the field less its 0). jobs_gen.py also refuses a longer text. */
static unsigned char *put_strn(unsigned char *o, const char *s, int max) { int n = strlen_(s); if (n > max) n = max; *(short *)o = (short)n; for (int i = 0; i < n; i++) o[2 + i] = s[i]; return o + 2 + n; }
static unsigned char *sox_in, *sox_out;
/* write buf to %TEMP%\kufmp_<file name> and fopen that (0 on failure) */
KTEXT static void *temp_open(const char *path, const char *mode, const void *buf, u32 len)
{
    void *k32 = (*(fn_gmh2 *)0x988170)("kernel32.dll");
    if (!k32) return 0;
    fn_gtp gtp = (fn_gtp)(*(fn_gpa2 *)0x98829C)(k32, "GetTempPathA");
    fn_wf wf = (fn_wf)(*(fn_gpa2 *)0x98829C)(k32, "WriteFile");
    if (!gtp || !wf) return 0;
    char tp[300]; u32 tl = gtp(200, tp);
    if (!tl || tl > 200) return 0;
    SPRINTF(tp + tl, "kufmp_%s", base_name(path));
    void *h = (*(fn_cf *)0x988134)(tp, 0x40000000, 0, 0, 2, 0x80, 0);
    if (h == (void *)-1) return 0;
    u32 w = 0; int ok = wf(h, buf, len, &w, 0) && w == len;
    (*(fn_ch *)0x988144)(h);
    return ok ? C_FOPEN(tp, mode) : 0;
}
/* v1.3 Fire at Will: AbilityInfo row 10 (Pour Oil - no handler, never offered) -> immediate troop ability, 0 SP, Ranged 1,
   tag @(FireAtWill) (our icon, sfont_reg), illustration of Direct Arrow; language row 10 -> name / description.
   Test 53 (USER 2026-12-15): row 14 (Firebag - no handler, owned by no job, codex combat 4.6) -> War Cry for the Heavy Maulers:
   "a version of the orcs enrage ability (perhaps the same icon coloured Blue)" - Enrage's row (immediate, 400 SP, needs nothing)
   with power 15 (USER: "I'd say 15%"; Enrage 30); the game's ability factory gives row 14 Enrage's case (jump table patch) and
   Enrage reads the power of the row it was cast with (mauler.c wc_act); the +10 % damage for 15 s is net.c wc_*. */
static const i32 afw_row[15] = { 10, 1, 0, 1, -1, -1, -1, 0, 0, 0, 0, 1, 1, -1, -1 };
static const i32 wc_row[15] = { 14, 1, 0, 1, -1, -1, -1, 15, 400, 0, 0, -1, -1, -1, -1 };
/* Test 55 (USER 2026-12-15): row 20 (Null - "N" picture, flag 2 like rows 10 / 14: never offered, a dummy icon UV) -> Elemental
   Assault for the Spellswords: "an enhanced version (let's call it Elemental Assault) which imbues their weapons with the learned
   magic skill they choose but applies a better modifier than the existing Elemental boost". The row is a copy of the file's
   Elemental Boost row 16 (same SP, time, needs any elemental 1) with id 20; the ability factory (no case for 20 - Null was never made) sends 20 to Elemental Boost's case
   (jump table patch) and mauler.c ea_mod makes the boost +75 % for a Spellsword troop (Elemental Boost +50 %). */
static char ea_nm[] __attribute__((section(".ktext_d"))) = "Elemental Assault";
static char ea_ds[] __attribute__((section(".ktext_d"))) = "The Spellswords imbue both blades with the element they know best: for a time their attacks deal 75% more damage and carry that element. Needs any elemental magic at level 1.";
static char ea_tg[] __attribute__((section(".ktext_d"))) = "@(ElementalAssault)";
static void *abil_fopen(const char *path, const char *mode, int k)
{
    void *f = C_FOPEN(path, mode);
    if (!f) return f;
    if (!sox_in) { sox_in = G_NEW(0x20000); sox_out = G_NEW(0x24000); }
    if (!sox_in || !sox_out) return f;
    u32 n = 0, r;
    while (n < 0x20000 && (r = C_FREAD(sox_in + n, 1, 0x20000 - n, f)) > 0) n += r;
    C_FCLOSE(f);
    f = C_FOPEN(path, mode);
    i32 rows = n >= 8 ? *(i32 *)(sox_in + 4) : 0;
    if (n < 8 || n >= 0x20000 || rows <= 20 || rows > 200) return f;
    const unsigned char *p = sox_in + 8, *rs[3] = { 0, 0, 0 }, *re[3] = { 0, 0, 0 }, *eb = 0;
    for (int i = 0; i < rows; i++) {
        int w = i == 10 ? 0 : i == 14 ? 1 : i == 20 ? 2 : -1;
        if (w >= 0) rs[w] = p;
        if (i == 16) eb = p;
        int l = k == 'I' ? 60 : 4; l += sox_str(p + l); l += sox_str(p + l);
        if (p + l > sox_in + n) return f;
        p += l;
        if (w >= 0) re[w] = p;
    }
    if (k == 'I' && (!eb || *(const i32 *)eb != 16)) return f;
    unsigned char *o = sox_out;
    const unsigned char *q = sox_in;
    for (int w = 0; w < 3; w++) {
        while (q < rs[w]) *o++ = *q++;
        if (k == 'I') {
            if (w == 2) { for (int i = 0; i < 15; i++) ((i32 *)o)[i] = ((const i32 *)eb)[i]; ((i32 *)o)[0] = 20; }
            else for (int i = 0; i < 15; i++) ((i32 *)o)[i] = w ? wc_row[i] : afw_row[i];
            o = put_str(o + 60, w == 2 ? ea_tg : w ? "@(WarCry)" : "@(FireAtWill)");
            o = put_str(o, w == 2 ? "IL_ABL_ELEMENTAL_BOOST.TGA" : w ? "IL_ABL_ENRAGE_HEAL.TGA" : "IL_ABL_DIRECT_ARROW.TGA");
        } else if (!w) {
            *(i32 *)o = 10;
            o = put_str(o + 4, "Fire at Will");
            o = put_str(o, "Toggle. While on, this troop shoots any enemy that comes within range whenever it has no orders, and never moves to chase. Use it again to switch it off.");
        } else if (w == 1) {
            *(i32 *)o = 14;
            o = put_str(o + 4, "War Cry");
            o = put_str(o, "The troop roars a battle cry: it heals 15% of its HP and deals 10% more damage for 15 seconds. Using it again while the cry lasts heals but does not lengthen it."   /* Test 58: Maulers and Dwarves */);
        } else {
            *(i32 *)o = 20;
            o = put_str(o + 4, ea_nm);
            o = put_str(o, ea_ds);
        }
        q = re[w];
    }
    while (q < sox_in + n) *o++ = *q++;
    void *g = temp_open(path, mode, sox_out, (u32)(o - sox_out));
    if (!g) return f;
    C_FCLOSE(f);
    return g;
}
/* Test 53 (USER 2026-12-15: restore the javelin troop later instead of overwriting; room for more custom troops): NEW
   CHARACTERS after the game's 69 (CharInfo rows = unit types). The loaders size their tables from the files' row counts
   (CharInfo FUN_007a8e50 count x 0x90, UnitUVID FUN_007ace80 count x 0x48, WorldMap_CharInfo FUN_007a98b0), so rows can be
   appended; every language CharInfo_<LANG> gets the same rows (its rows are written by index). The exe's only fixed lists of
   69 are the unit factory switch (0x58F925) and the body / portrait picture names (0x81C8D0): orcarch.c maps a new character to
   the class of an existing one and to its picture names. A new row is a copy of its source character with its own model jobs.
   Only files with exactly the game's 69 rows are extended (anything else is left alone). */
struct nchar { short id, src, model, model3, cls; const char *name; };
static const struct nchar nchars[] = {
    { SS_CH, 25, 20, 9, 4, "Sand-Stalker" },    /* Orc Infantry soldier; K2UnitJob 20 = C_ORC_ARCHER.K2A (Orc); axe switch 9; human archer class */
    { HM_CH, 10, 69, -1, 10, "Heavy Mauler" },  /* Knight soldier; K2UnitJob 69 = C_HUMAN_MAULER.K2A (Human); knight's (melee) class */
    { SW_CH, 18, 70, -1, 18, "Spellsword" },    /* Test 55: Dark Elf Fighter soldier; K2UnitJob 70 = C_ELF_SPELLSWORD.K2A (Elf); D.Fighter's (melee) class */
    { SG_CH, 1, 71, -1, 1, "Sergeant" },        /* Test 55: Infantry soldier; K2UnitJob 71 = C_HUMAN_SERGEANT.K2A (Human); Infantry's (melee) class */
    { DM_CH, 53, 72, -1, 53, "Dwarf" },         /* Test 55: Dwarf soldier with a hammer / long axe; K2UnitJob 72 = C_DWARF_MAULER.K2A (Dwarf body 34); the dwarf's class */
    { TH_CH, 36, 73, -1, 36, "Thane" },
    { HK_CH, 49, 74, -1, 49, "Arein High Knight" },   /* USER 2026-12-16: Dark Elf Guard soldier (male elf, its melee class); K2UnitJob 74 = body 33 + C_ELF_HIGHKNIGHT.K2A (Gerald's moves) */         /* USER 2026-12-16: the hero Thane - Rupert's stats and class (K2PlayerRupert / K2Rupert); K2UnitJob 73 = dwarf body 34 + C_THANE.K2A */
    { TK_CH, 16, 75, 75, 12, "Dwarf Battle Tank" },   /* USER 2026-12-18: the catapult engine's row (size, speeds, turn actions) with the mortar man's class (K2MortarUnit, net/tank.c); K2UnitJob 75 = catapult body 8 + C_DWARF_TANK.K2A; model3 = its own (it never switches to a sword) */
    { CN_CH, 53, 76, 77, 12, "Dwarven Cannoneer" },   /* USER 2026-12-19: the Dwarf soldier's row (size, speeds, turn) with the mortar man's class (K2MortarUnit, net/cannoneer.c); K2UnitJob 76 = dwarf body 34 + C_DWARF_CANNONEER.K2A; model3 = the axe set's row 77 (preloaded) */
    { CA_CH, 53, 77, -1, 12, "Dwarven Cannoneer" },
    { SC_CH, 30, 78, 78, 12, "Scorpion Catapult" },   /* USER 2026-12-20: the Scorpion's row (size, speeds) with the mortar man's class (K2MortarUnit, net/scorpcat.c); K2UnitJob 78 = Scorpion body 9 + C_SCORPION_CATAPULT.K2A (the Scorpion's own walk / claw / sting / death slots + the catapult's set-up / throw / pack); model3 = its own (never switches) */   /* its axe set: K2UnitJob 77 = dwarf body 34 + C_DWARF_CANNONEER_AXE.K2A (the dwarf's moves, his 1-handed axes) - only reached by cn_sw's model switch */
    { SM_CH, 30, 78, -1, 12, "Scorpion Catapult" },   /* 64i: its melee set (same model / look, not the catapult character: K2MortarUnit fights with the claws and sting already in C_SCORPION_CATAPULT.K2A slots 0x0B-0x0E) */
};
#define CH0 69
#define NCHAR ((int)(sizeof(nchars) / sizeof(nchars[0])))
#define JV_CH 9      /* Test 54: the game's own C_HU_JAVELINEER, restored (no model in the game: K2UnitJob 7 C_HUMAN_JAVELIN.K2A) */
#define JV_JOB 68
KTEXT __attribute__((used, noinline)) int nch_case(int ch)   /* factory: the existing character whose class a new one gets, -1 none */
{
    if (ch == JV_CH) return 4;   /* Test 54: the Javelineer on the human archer class (the game sent 9 to the plain melee case) */
#pragma nounroll   /* (USER 2026-12-16: + Thane made these loops 66-entry jump tables in the full .rodata) */
    for (int i = 0; i < NCHAR; i++) if (nchars[i].id == ch) return nchars[i].cls;
    return -1;
}
KTEXT __attribute__((used, noinline)) int nch_src(int ch)    /* picture names: the source character's */
{
    if (ch == JV_CH) return 3;   /* Test 54: the Javelineer has no pictures of its own -> the Spearman's */
    if (ch == TH_CH) return 53;  /* Thane: the dwarf's names (UV_HU_HERO_DWARF_5_Bdy / _Prt - his look 5; bfb_t row 74) */
#pragma nounroll
    for (int i = 0; i < NCHAR; i++) if (nchars[i].id == ch) return nchars[i].src;
    return ch;
}
static void *ch_fopen(const char *path, const char *mode, int k)
{
    void *f = C_FOPEN(path, mode);
    if (!f) return f;
    if (!sox_in) { sox_in = G_NEW(0x20000); sox_out = G_NEW(0x24000); }
    if (!sox_in || !sox_out) return f;
    u32 n = 0, r;
    while (n < 0x20000 && (r = C_FREAD(sox_in + n, 1, 0x20000 - n, f)) > 0) n += r;
    C_FCLOSE(f);
    f = C_FOPEN(path, mode);
    if (n < 8 || n >= 0x20000 || *(i32 *)(sox_in + 4) != CH0) return f;
    int rl = k == 'C' ? 140 : k == 'U' ? 72 : k == 'K' ? 28 : 0;
    const unsigned char *rows[CH0]; const unsigned char *p = sox_in + 8;
    for (int i = 0; i < CH0; i++) {
        rows[i] = p; int l = rl ? rl : 4 + sox_str(p + 4);
        if (p + l > sox_in + n || *(const i32 *)p != i) return f;
        p += l;
    }
    unsigned char *o = sox_out;
    for (const unsigned char *q = sox_in; q < p; q++) *o++ = *q;
    *(i32 *)(sox_out + 4) = CH0 + NCHAR;
    /* Test 54: the Javelineer (row 9) gets its model K2UnitJob 7 (C_HUMAN_JAVELIN.K2A) - only while it has none (the game's row) -
       and, in UnitUVID, the Spearman's pictures (row 3) while its own are all -1 */
    {
        i32 *r9 = (i32 *)(sox_out + (rows[JV_CH] - sox_in));
        if (k == 'C' && r9[1] == -1) r9[1] = 7;
        if (k == 'U') {
            int none = 1;
            for (int i = 1; i < 18; i++) if (r9[i] != -1) none = 0;
            if (none) for (int i = 1; i < 18; i++) r9[i] = ((const i32 *)rows[3])[i];
        }
    }
    for (int c = 0; c < NCHAR; c++) {
        const struct nchar *C = &nchars[c];
        if (C->id != CH0 + c) return f;
        if (k == 'H') { *(i32 *)o = C->id; o = put_str(o + 4, C->name); continue; }
        for (int i = 0; i < rl; i++) o[i] = rows[C->src][i];
        ((i32 *)o)[0] = C->id;
        if (k == 'C') { ((i32 *)o)[1] = C->model; ((i32 *)o)[2] = -1; ((i32 *)o)[3] = C->model3; }
        /* Test 61e (USER 2026-12-19, Iddy's video: the tank "just spins in place when attempting to attack ... doesn't fire"): it had
           the catapult's turn step (CharInfo angle_div 300 = 0.6 deg per update, siege-engine turn actions waiting for the model's
           "turn finished" 0x36), while its mortar-man class code expects a soldier's turn - the target moved on before the slow
           turn ended, so it never fired. 28 (6.4 deg per update, a half turn in about a second): below 30 the unit turns as foot
           soldiers / the mortar man do (K2UnitBase +0x43, codex k2a.md 6; the mortar man has 16). */
        if (k == 'C' && C->id == TK_CH) ((i32 *)o)[24] = TK_TURN;
        /* USER 2026-12-19 16:08 (Iddy's stream: "when it's engaged in melee it's now turning so quickly ... it looks really odd"): the
           catapult's turn_speed 400 (CharInfo col 16; above 180 counts as instant, FUN_0058ABC0) -> TK_TSPD, slower than a soldier
           (the mortar man 70). K2MortarUnit still adds 1000 while it is deployed (0x501190), as for the mortar men. */
        if (k == 'C' && C->id == TK_CH) ((i32 *)o)[16] = TK_TSPD;
        if (k == 'C' && (C->id == SC_CH || C->id == SM_CH)) { ((i32 *)o)[24] = SC_TURN; ((i32 *)o)[16] = SC_TSPD; }   /* USER 2026-12-20: Scorpion Catapult, as the tank (64i: its melee set too) */
        o += rl;
    }
    for (const unsigned char *q = p; q < sox_in + n; q++) *o++ = *q;   /* "THEND" trailer */
    void *g = temp_open(path, mode, sox_out, (u32)(o - sox_out));
    if (!g) return f;
    C_FCLOSE(f);
    return g;
}
/* Job tree layout (USER 2026-12-18 15:03): the game's own rows get the other ends of the new link lines - Archer east and Sapper
   west -> the Elf Ranger (65, between them: the old Archer - Sapper line now runs Archer - Elf Ranger - Sapper), Longbow north-east
   -> Elf Ranger, Infantry west -> Heavy Mauler (67), Spearmen north-west -> Sergeant (70). Each only if the slot still holds the
   game's value (any other JobInfo is left alone). Link slots 3-10 = N, NE, E, SE, S, SW, W, NW. Lines only: job changes still go
   by the requirements. */
KT2 __attribute__((noinline)) static void tl_fix(unsigned char *out, const unsigned char **rows, const unsigned char *in)
{
    static signed char fx[5][4] KT2_D = { { 0, 2, 10, 65 }, { 10, 6, 0, 65 }, { 1, 1, -1, 65 }, { 2, 6, -1, 67 }, { 3, 7, -1, 70 } };
    for (int i = 0; i < 5; i++) {
        i32 *v = (i32 *)(out + (rows[fx[i][0]] - in));
        if (v[0] == fx[i][0] && v[3 + fx[i][1]] == fx[i][2]) v[3 + fx[i][1]] = fx[i][3];
    }
    /* USER 2026-12-20 09:18 (orc tree, for the Scorpion Catapult): "shift everything up a row - orc sapper in between orc infantry and
       the ghoul - scorpion in the sappers position - scorpion catapults below in the original scorpion position". Sapper (28) col 3
       row 1 -> row 0, Scorpion (29) row 2 -> row 1; the Catapult (74) takes col 3 row 2. Lines: Infantry E -> Sapper (was the Ghoul,
       now through the Sapper) and its SE (the old Sapper line) off; Ghoul N off, W -> Sapper; Sapper W Infantry, E Ghoul, S
       Scorpion, SE Dirigible (kept), its old NW off; Scorpion S -> the Catapult (was the Mammoth); Mammoth N -> the Catapult.
       {job, JobInfo int index (1 col, 2 row, 3-10 link N..NW), the game's value, new} - each only if still the game's value. */
    static signed char mv[11][4] KT2_D = { { 28, 2, 1, 0 }, { 29, 2, 2, 1 }, { 23, 5, 33, 28 }, { 23, 6, 28, -1 }, { 33, 3, 23, -1 },
        { 33, 9, 23, 28 }, { 28, 9, -1, 23 }, { 28, 5, -1, 33 }, { 28, 10, 23, -1 }, { 29, 7, 30, 74 }, { 30, 3, 29, 74 } };   /* the Sapper's S (Scorpion) / SE (Dirigible) stay as they are */
    for (int i = 0; i < 11; i++) {
        i32 *v = (i32 *)(out + (rows[mv[i][0]] - in));
        if (v[0] == mv[i][0] && v[mv[i][1]] == mv[i][2]) v[mv[i][1]] = mv[i][3];
    }
}
KTEXT void *sox_fopen(const char *path, const char *mode)
{
    int k = path ? sox_kind(path) : 0;
    if (!k) return C_FOPEN(path, mode);
    if (k == 'I' || k == 'N') return abil_fopen(path, mode, k);
    if (k == 'C' || k == 'U' || k == 'K' || k == 'H') return ch_fopen(path, mode, k);
    void *f = C_FOPEN(path, mode);
    if (!f) return f;
    if (!sox_in) { sox_in = G_NEW(0x20000); sox_out = G_NEW(0x24000); }
    if (!sox_in || !sox_out) return f;
    u32 n = 0, r;
    while (n < 0x20000 && (r = C_FREAD(sox_in + n, 1, 0x20000 - n, f)) > 0) n += r;
    C_FCLOSE(f);
    f = C_FOPEN(path, mode);                            /* fallback: the original file, unchanged */
    if (n < 8 || n >= 0x20000 || *(i32 *)(sox_in + 4) != JOB0) return f;
    /* rows */
    const unsigned char *rows[JOB0]; const unsigned char *p = sox_in + 8;
    for (int i = 0; i < JOB0; i++) { rows[i] = p; int l = row_len(k, p); if (l <= 0 || p + l > sox_in + n) return f; p += l; }
    unsigned char *o = sox_out;
    for (const unsigned char *q = sox_in; q < p; q++) *o++ = *q;
    *(i32 *)(sox_out + 4) = JOB0 + NJOB;
    if (k == 'J') tl_fix(sox_out, rows, sox_in);
    for (int j = 0; j < NJOB; j++) {
        const struct njob *J = &njobs[j]; const unsigned char *b = rows[J->base]; int bl = row_len(k, b);
        if (k == 'T' || k == 'A' || k == 'W') {
            for (int i = 0; i < bl; i++) o[i] = b[i];
            *(i32 *)o = J->id;
            if (k == 'T') for (int i = 0; i < 32 && njob_ti[j][i][0] >= 0; i++)   /* Dwarf Battle Tank: 24 columns (was 16) */ ((i32 *)o)[njob_ti[j][i][0]] = njob_ti[j][i][1];
            /* v1.5 (USER): the soldiers' equipment lists = their character's own items (Elf sword/ring/bow/staff etc.) */
            if (k == 'W' && njob_eq[j][0] != -2) for (int i = 0; i < 6; i++) ((i32 *)o)[1 + i] = njob_eq[j][i];
            /* Test 52: own ability list (Sand-Stalkers: archer abilities + the orcs' Enrage, not the Orc Heavy's) */
            if (k == 'A' && njob_ab[j][0] != -2) for (int i = 0; i < 5; i++) ((i32 *)o)[1 + i] = njob_ab[j][i];
            o += bl;
        } else if (k == 'J') {
            i32 *v = (i32 *)o; for (int i = 0; i < 17; i++) v[i] = ((const i32 *)b)[i];
            v[0] = J->id; v[1] = J->col; v[2] = J->row; for (int i = 3; i < 11; i++) v[i] = J->ln[i - 3];   /* USER 2026-12-18 15:03: link lines (jobs_gen ln) */
            for (int i = 0; i < 6; i++) v[11 + i] = J->req[i];
            o += 68; char tk[40]; SPRINTF(tk, "@%s", J->tok); o = put_str(o, tk);
            /* v1.5.1 test 30 (USER 2026-12-06): its own description picture, Data\\Interface\\job_illust\\IL_job_<token>.tga (.dds), not
               the base job's (none for the Encablossa) - assets/job_illust, scripts/tools/job_illust.py */
            { SPRINTF(tk, "IL_job_%s", J->tok + 1); char *q = tk; while (*q && *q != ')') q++; q[0] = '.'; q[1] = 't'; q[2] = 'g'; q[3] = 'a'; q[4] = 0; o = put_str(o, tk); }
        } else if (k == 'L') { *(i32 *)o = J->id; o = put_str(o + 4, J->name); }
        else if (k == 'M') { *(i32 *)o = J->id; o = put_strn(o + 4, J->name, 0x3F); o = put_strn(o, J->desc, 0xFF); }   /* Test 64i: the loader's fixed fields (0x40 / 0x100) */
    }
    if (k == 'A') {   /* v1.3 Fire at Will for Archer, Longbow, Dark Elf Archer (E: Enca Spitter) */
        for (unsigned char *rw = sox_out + 8; rw + 24 <= o; rw += 24) {
            i32 *v = (i32 *)rw;
            if (!(v[0] == 0 || v[0] == 1 || v[0] == 13 || v[0] == 18 || v[0] == 62 || v[0] == 65 || v[0] == SS_JOB || v[0] == TK_JOB || v[0] == CN_JOB)) continue;   /* 64g (USER 2026-12-20 08:34): + Dwarf Battle Tank, Dwarven Cannoneers (the Mortar's classes, as the Mortar's own Fire at Will) */   /* v1.4: + Mortar 13 (USER); Test 51: + Elf Archer 65; Test 52: + Sand-Stalkers */
            for (int q = 1; q < 6; q++) { if (v[q] == 10) break; if (v[q] < 0) { v[q] = 10; break; } }
        }
    }
    for (const unsigned char *q = p; q < sox_in + n; q++) *o++ = *q;   /* "THEND" trailer */
    void *g = temp_open(path, mode, sox_out, (u32)(o - sox_out));
    if (!g) return f;
    C_FCLOSE(f);
    if (k == 'T') jobs_rows = 1;
    return g;
}

/* Font2.dds is read whole (0x88FB50) before the texture is made: write each icon's DXT5 blocks (11x11 blocks = 44x44 px) into
   its spot if every alpha there is 0 (spots chosen free in the shipped and community Font2). */
/* TEST50c: decode every texel's alpha. Keaton's community Font2 stores empty cells as a0 = 255, a1 = 0 with every code 1
   (= alpha 0); the old test only took the a0 = a1 = 0 form, so on her Font2 no job / Fire at Will / colour icon was placed. */
static int blk_clear(const unsigned char *a)
{
    int a0 = a[0], a1 = a[1];
    u32 lo = a[2] | (a[3] << 8) | (a[4] << 16), hi = a[5] | (a[6] << 8) | (a[7] << 16);
    for (int i = 0; i < 16; i++) {
        int c = ((i < 8 ? lo >> (3 * i) : hi >> (3 * (i - 8)))) & 7, v;
        if (c == 0) v = a0; else if (c == 1) v = a1;
        else if (a0 > a1) v = ((8 - c) * a0 + (c - 1) * a1) / 7;
        else if (c == 6) v = 0; else if (c == 7) v = 255;
        else v = ((6 - c) * a0 + (c - 1) * a1) / 5;
        if (v) return 0;
    }
    return 1;
}
/* v1.2E packed block -> DXT5: alpha block a0 = 255, a1 = 0 (8-value mode), code 0 = opaque / 1 = transparent per texel.
   grey: colour endpoints to dimmed grey (the 'not usable' ability icon) */
#define AFW_UX 216
#define AFW_UY 176
#define AFW_GX 632
#define AFW_GY 364
#define WC_UX 0     /* Test 53: War Cry icon and its greyed copy, Font2 bottom half (y >= 512, made by tex_fix) */
#define WC_UY 560
#define WC_GX 40
#define WC_GY 560
#define EA_UX 80    /* Test 55: Elemental Assault icon and its greyed copy, next to War Cry's */
#define EA_UY 560
#define EA_GX 120
#define EA_GY 560
static int afw_placed, wc_placed, ea_placed;
static unsigned short grey565(unsigned short c)
{
    int r = (c >> 11) * 255 / 31, g = ((c >> 5) & 63) * 255 / 63, b = (c & 31) * 255 / 31, l = (r * 30 + g * 59 + b * 11) / 100 * 3 / 5;
    return (unsigned short)(((l * 31 / 255) << 11) | ((l * 63 / 255) << 5) | (l * 31 / 255));
}
static void pk_put(unsigned char *d, const unsigned char *s2, int grey)
{
    u32 m = s2[0] | (s2[1] << 8), lo = 0, hi = 0;
    for (int t = 0; t < 8; t++) if (!(m >> t & 1)) lo |= 1u << (3 * t);
    for (int t = 0; t < 8; t++) if (!(m >> (t + 8) & 1)) hi |= 1u << (3 * t);
    d[0] = 255; d[1] = 0;
    d[2] = (unsigned char)lo; d[3] = (unsigned char)(lo >> 8); d[4] = (unsigned char)(lo >> 16);
    d[5] = (unsigned char)hi; d[6] = (unsigned char)(hi >> 8); d[7] = (unsigned char)(hi >> 16);
    for (int i = 0; i < 8; i++) d[8 + i] = s2[2 + i];
    if (grey) {   /* DXT5 colour blocks always use 4-colour interpolation, so the endpoint order does not matter */
        unsigned short c0 = grey565(d[8] | (d[9] << 8)), c1 = grey565(d[10] | (d[11] << 8));
        d[8] = (unsigned char)c0; d[9] = (unsigned char)(c0 >> 8); d[10] = (unsigned char)c1; d[11] = (unsigned char)(c1 >> 8);
    }
}
/* TEST25 (USER idea): six new team colours (game colours 6-11: black, white, turquoise, orange, pink, grey). The game asks for
   "<group>_<colour+1>" team textures (0x6BAE90); for 7-12 the loader (hook 0x87D646, tc_name) reads "<group>_1" instead, under
   the new name, on the whole-file path, and tex_fix recolours its DXT1 colour endpoints (luminance -> new colour). The game's
   per-group colour table only has 6 colours (0x6AB800 fill / 0x6AB8F0 lookup) -> colours 6+ go into tc_tab. */
#include "colicons.inc"
static int tc_pending = -1; static char tc_src[64] __attribute__((section(".data")));
static int ci_placed;
static const unsigned char tc_rgb[6][3] = { {0,0,0}, {255,255,255}, {38,196,186}, {244,132,26}, {242,112,182}, {128,128,128} };
KTEXT __attribute__((noinline)) static int lcase(int c) { return c >= 'A' && c <= 'Z' ? c + 32 : c; }
#ifdef KUF_ENCA
KTEXT __attribute__((noinline)) static int pfx_i(const char *s, const char *p) { while (*p) { if (lcase(*s) != *p) return 0; s++; p++; } return 1; }
#endif
KTEXT __attribute__((noinline)) int tc_name(char *dds)
{
    tc_pending = -1;
    if (!dds) return 0;
    int n = 0; while (dds[n] && n < 250) n++;
    if (n < 10 || lcase(dds[n - 4]) != '.' || lcase(dds[n - 3]) != 'd' || lcase(dds[n - 2]) != 'd' || lcase(dds[n - 1]) != 's') return 0;
#ifdef KUF_ENCA
    {   /* E.Regnier (look 1 of Regnier): C_DP_RNE_* -> C_DP_RN_*, UV_DU_HERO_REGNIER_1_* -> _0_; darkened (tc_tint 100) */
        char *bn = (char *)base_name(dds); int hit = 0;
        if (pfx_i(bn, "c_dp_rne_")) { for (char *p = bn + 7; (p[0] = p[1]) != 0; p++) continue; hit = 1; }
        else if (pfx_i(bn, "uv_du_hero_regnier_1_")) { bn[19] = '0'; hit = 1; }
        if (hit) { int k = 0; while (bn[k] && k < 63) { tc_src[k] = bn[k]; k++; } tc_src[k] = 0; tc_pending = 100; return 1; }
    }
#endif
#if 0   /* USER 2026-11-23: normal Regnier must keep his look - E.Regnier is darkened per unit by a light instead (rn_e_light) */
    {   /* E build (USER): E.Regnier, the Encablossa hero - Regnier's own textures (C_DP_RN*, E_DP_RN*; not the team-colour ones)
           are read on the whole-file path and darkened in tex_fix (tc_tint mode 100) */
        const char *bn = base_name(dds); int rn = 0;
        if ((lcase(bn[0]) == 'c' || lcase(bn[0]) == 'e') && bn[1] == '_' && lcase(bn[2]) == 'd' && lcase(bn[3]) == 'p' && bn[4] == '_' && lcase(bn[5]) == 'r' && lcase(bn[6]) == 'n') {
            rn = 1;
            for (int i = 0; bn[i + 3]; i++) if (lcase(bn[i]) == 't' && lcase(bn[i + 1]) == 'e' && lcase(bn[i + 2]) == 'a' && lcase(bn[i + 3]) == 'm') rn = 0;
        }
        if (rn) { int k = 0; while (bn[k] && k < 63) { tc_src[k] = bn[k]; k++; } tc_src[k] = 0; tc_pending = 100; return 1; }
    }
#endif
    int e = n - 4, b = e;
    while (b > 0 && dds[b - 1] >= '0' && dds[b - 1] <= '9') b--;
    if (b == e || b < 6 || dds[b - 1] != '_' || e - b > 2) return 0;
    int num = 0; for (int i = b; i < e; i++) num = num * 10 + dds[i] - '0';
    /* TEST25 (USER colour check, Test 24: yellow came out red, red and brown right): the game's textures sit one file further than
       colour+1 suggests - colour c shows "<group>_<c+2>" (c0 blue _2, c1 yellow/ochre _3, c2 red _4, c3 green _5, c4 purple _6).
       So colour 5 asks for _7 (no such file: was the mesh's own red) and colours 6-11 for _8.._13 - all made here from _1. */
    if (num < 7 || num > 13) return 0;
    if (lcase(dds[b - 5]) != 't' || lcase(dds[b - 4]) != 'e' || lcase(dds[b - 3]) != 'a' || lcase(dds[b - 2]) != 'm') return 0;
    dds[b] = '1'; dds[b + 1] = '.'; dds[b + 2] = 'd'; dds[b + 3] = 'd'; dds[b + 4] = 's'; dds[b + 5] = 0;
    const char *bn = base_name(dds); int k = 0; while (bn[k] && k < 63) { tc_src[k] = bn[k]; k++; } tc_src[k] = 0;
    tc_pending = num - 2;
    return 1;
}
KTEXT __attribute__((noinline)) static int c565_l(unsigned short c) { int r = (c >> 11) * 255 / 31, g = ((c >> 5) & 63) * 255 / 63, b = (c & 31) * 255 / 31; return (r * 30 + g * 59 + b * 11) / 100; }
KTEXT __attribute__((noinline)) static unsigned short tc_col(int L, int c)
{
    int r, g, b;
    if (c == 5) { int f = 40 + L * 215 / 255; r = 150 * f / 255; g = 92 * f / 255; b = 48 * f / 255; }   /* TEST25: brown (colour 5 has no file) */
    else if (c == 6) r = g = b = 16 + L * 72 / 255;          /* black: very dark, shading kept */
    else if (c == 7) r = g = b = 150 + L * 105 / 255;        /* white */
    else if (c == 11) r = g = b = 58 + L * 135 / 255;        /* grey */
    else {
        const unsigned char *t = tc_rgb[c - 6]; int f = 40 + L * 215 / 255, h = L > 190 ? (L - 190) * 2 : 0;
        r = t[0] * f / 255; g = t[1] * f / 255; b = t[2] * f / 255;
        r += h * (255 - r) / 160; g += h * (255 - g) / 160; b += h * (255 - b) / 160;
    }
    if (r > 255) r = 255; if (g > 255) g = 255; if (b > 255) b = 255;
    return (unsigned short)(((r * 31 / 255) << 11) | ((g * 63 / 255) << 5) | (b * 31 / 255));
}
/* TEST31 (USER, Iddy: the new colours look plain, no detailing next to the original ones): the original colour files are the
   blue one (_1) with only the hue changed - trims, metal and other parts keep their colours, light and dark stay. Same here:
   each colour endpoint whose hue is the texture's own team hue (found per texture) gets the new hue (or no saturation for
   black / white / grey) with its saturation and brightness scaled; everything else is left as it is. */
KTEXT __attribute__((noinline)) static void c565_hsv(unsigned short c, float *h, float *s, float *v)
{
    float r = (float)(c >> 11) / 31.0f, g = (float)((c >> 5) & 63) / 63.0f, b = (float)(c & 31) / 31.0f;
    float mx = r > g ? (r > b ? r : b) : (g > b ? g : b), mn = r < g ? (r < b ? r : b) : (g < b ? g : b), d = mx - mn;
    *v = mx; *s = mx > 0.0f ? d / mx : 0.0f;
    if (d <= 0.0f) { *h = 0.0f; return; }
    float x = mx == r ? (g - b) / d : mx == g ? (b - r) / d + 2.0f : (r - g) / d + 4.0f;
    if (x < 0.0f) x += 6.0f;
    *h = x / 6.0f;
}
KTEXT __attribute__((noinline)) static unsigned short hsv_565(float h, float s, float v)
{
    if (s < 0.0f) s = 0.0f; if (s > 1.0f) s = 1.0f; if (v < 0.0f) v = 0.0f; if (v > 1.0f) v = 1.0f;
    h -= (float)(int)h; if (h < 0.0f) h += 1.0f;
    float x = h * 6.0f; int k = (int)x; float f = x - (float)k;
    float p = v * (1.0f - s), q = v * (1.0f - f * s), t = v * (1.0f - (1.0f - f) * s), r, g, b;
    switch (k % 6) { case 0: r = v; g = t; b = p; break; case 1: r = q; g = v; b = p; break; case 2: r = p; g = v; b = t; break;
                     case 3: r = p; g = q; b = v; break; case 4: r = t; g = p; b = v; break; default: r = v; g = p; b = q; }
    return (unsigned short)(((int)(r * 31.0f + 0.5f) << 11) | ((int)(g * 63.0f + 0.5f) << 5) | (int)(b * 31.0f + 0.5f));
}
/* per colour 5..11: hue (-1 = grey), saturation factor, brightness factor, brightness offset */
static const float tc_hsv[7][4] = {
    { 0.075f, 1.00f, 0.75f, 0.00f },   /* 5 brown */
    { -1.0f,  0.00f, 0.45f, 0.02f },   /* 6 black: dark, shading kept */
    { -1.0f,  0.00f, 0.85f, 0.32f },   /* 7 white: a touch below pure white so white trims still show */
    { 0.48f,  1.00f, 1.05f, 0.00f },   /* 8 turquoise */
    { 0.07f,  1.15f, 1.20f, 0.00f },   /* 9 orange */
    { 0.92f,  0.75f, 1.25f, 0.00f },   /* 10 pink */
    { -1.0f,  0.00f, 0.75f, 0.12f },   /* 11 grey */
};
KTEXT __attribute__((noinline)) static unsigned short tc_rec(unsigned short c, float th, int col)
{
    float h, s, v;
    c565_hsv(c, &h, &s, &v);
    float dh = h - th; if (dh > 0.5f) dh -= 1.0f; if (dh < -0.5f) dh += 1.0f;
    if (s < 0.12f || dh > 0.14f || dh < -0.14f) return c;   /* not the team colour: keep */
    const float *t = tc_hsv[col - 5];
    float lift = v < 0.25f ? t[3] * v * 4.0f : t[3];            /* near-black stays near-black (background, deep folds) */
    return t[0] < 0.0f ? hsv_565(0.0f, 0.0f, lift + v * t[2]) : hsv_565(t[0], s * t[1], v * t[2]);
}
/* E build: E.Regnier - grey skin, cloth and armour (gold -> dark steel); strong reds (horns, glow) stay */
KTEXT __attribute__((noinline)) static unsigned short rn_dark(unsigned short c)
{
    float h, s, v; c565_hsv(c, &h, &s, &v);
    if ((h < 0.045f || h > 0.94f) && s > 0.45f && v > 0.22f) return c;
    return hsv_565(0.0f, 0.0f, v * 0.62f + 0.02f);
}
KTEXT __attribute__((noinline)) static void tc_tint(unsigned char *buf, int size, int c)
{
    int bs, co;
    if ((c < 5 || c > 11) && c != 100) return;
    if (buf[84] == 'D' && buf[85] == 'X' && buf[86] == 'T' && buf[87] == '1') { bs = 8; co = 0; }
    else if (buf[84] == 'D' && buf[85] == 'X' && buf[86] == 'T' && (buf[87] == '3' || buf[87] == '5')) { bs = 16; co = 8; }
    else return;
    int nb = (size - 128) / bs, hist[36];
    for (int k = 0; k < 36; k++) hist[k] = 0;
    for (int i = 0; i < nb; i++) {                           /* the texture's team hue: most common blue-ish hue of saturated endpoints */
        unsigned char *d = buf + 128 + i * bs + co;
        for (int e = 0; e < 2; e++) {
            float h, sa, v; c565_hsv((unsigned short)(d[e * 2] | d[e * 2 + 1] << 8), &h, &sa, &v);
            if (sa > 0.3f && v > 0.2f) { int k = (int)(h * 36.0f); if (k > 35) k = 35; hist[k]++; }
        }
    }
    int best = 20; for (int k = 15; k < 26; k++) if (hist[k] > hist[best]) best = k;   /* the source (_1) is always the blue one: look only around blue, or brown rock wins on C_DU_DG */
    float th = ((float)best + 0.5f) / 36.0f;
    for (int i = 0; i < nb; i++) {
        unsigned char *d = buf + 128 + i * bs + co;
        unsigned short c0 = d[0] | d[1] << 8, c1 = d[2] | d[3] << 8, n0, n1;
        u32 ix = d[4] | d[5] << 8 | d[6] << 16 | (u32)d[7] << 24;
        if (c == 100) { n0 = rn_dark(c0); n1 = rn_dark(c1); } else { n0 = tc_rec(c0, th, c); n1 = tc_rec(c1, th, c); }
        if (n0 == c0 && n1 == c1) continue;                     /* nothing of the team colour in this block */
        if (bs == 16 || c0 > c1) {                               /* 4-colour block: keep c0 > c1 */
            if (n0 < n1) { unsigned short t = n0; n0 = n1; n1 = t; ix ^= 0x55555555u; }
            if (n0 == n1) { n1 = 0; ix = 0; if (!n0) n0 = 1; }   /* flat block: every texel = c0 (a -1 would borrow into another channel) */
        } else if (n0 > n1) {                                    /* 3-colour + transparent block: keep c0 <= c1 */
            unsigned short t = n0; n0 = n1; n1 = t;
            for (int k = 0; k < 16; k++) { u32 v = ix >> (2 * k) & 3; if (v < 2) ix ^= 1u << (2 * k); }
        }
        d[0] = (unsigned char)n0; d[1] = (unsigned char)(n0 >> 8); d[2] = (unsigned char)n1; d[3] = (unsigned char)(n1 >> 8);
        d[4] = (unsigned char)ix; d[5] = (unsigned char)(ix >> 8); d[6] = (unsigned char)(ix >> 16); d[7] = (unsigned char)(ix >> 24);
    }
}
static struct { short key, tex[7]; } tc_tab[64] __attribute__((section(".data"))); static int tc_n;   /* TEST28: game colours 6..12 */
KTEXT __attribute__((noinline)) void tc_fill(int key, int tex, int c)
{
    if (c < 6 || c > 12) return;
    int i = 0; while (i < tc_n && tc_tab[i].key != (short)key) i++;
    if (i == tc_n) { if (tc_n >= 64) return; tc_tab[i].key = (short)key; for (int k = 0; k < 7; k++) tc_tab[i].tex[k] = -1; tc_n++; }
    tc_tab[i].tex[c - 6] = (short)tex;
}
KTEXT __attribute__((noinline)) int tc_get(int key, int c)
{
    if (c < 6 || c > 12) return -1;
    for (int i = 0; i < tc_n; i++) if (tc_tab[i].key == (short)key) return tc_tab[i].tex[c - 6];
    return -1;
}
/* Test 53 (USER 2026-12-15 "expand the space as keaton is also working on custom jobs so we will need room to add more in
   future"): Font2 is made TWICE AS TALL when it is read. Every user of the sheet divides by the texture's own size (font glyphs
   and K2UVSpecialFontTable pictures: FUN_0074a140 asks the texture for its size, command 0x436 at 0x73B790; UV lists: X / texture
   width), so a 1024x1024 sheet whose top half is the file keeps every picture where it was and adds an empty 1024x512 half
   (y 512-1023) for new icons. Only a 1024x512 single-level DXT5 file is enlarged (Steam's and Keaton's); the new buffer is made
   with the game's malloc (0x8D664F) because the reader frees it with the game's free (0x8D6658, 0x87D837) - the old one is
   freed here. f2_h = the height our icon UVs divide by (uv_setup). */
static int f2_h __attribute__((section(".ktext_d"))) = 512;   /* the .data / .bss area is full */
KTEXT int tex_fix(const char *name, unsigned char **pb, int size)
{
    unsigned char *buf = pb ? *pb : 0;
    if (tc_pending >= 0 && name && buf && size > 128 && ieq(base_name(name), tc_src)) tc_tint(buf, size, tc_pending);
    tc_pending = -1;
    if (!name || !buf || size < 128 || !ieq(base_name(name), "font2.dds")) return size;
    if (buf[84] != 'D' || buf[85] != 'X' || buf[86] != 'T' || buf[87] != '5') return size;
    int h = *(i32 *)(buf + 12), w = *(i32 *)(buf + 16), stride = (w / 4) * 16;
    if (w < 256 || h < 256 || 128 + stride * (h / 4) > size) return size;
    if (w == 1024 && h == 512 && *(i32 *)(buf + 28) <= 1 && size == 128 + stride * 128) {
        int ns = 128 + stride * 256;
        unsigned char *nb = ((unsigned char *(*)(u32))0x8D664F)((u32)ns);
        if (nb) {
            for (int i = 0; i < size / 4; i++) ((u32 *)nb)[i] = ((u32 *)buf)[i];
            for (int i = size / 4; i < ns / 4; i++) ((u32 *)nb)[i] = 0;   /* DXT5 blocks of zeros: alpha 0 everywhere */
            *(i32 *)(nb + 12) = 1024;                           /* height */
            if (*(u32 *)(nb + 8) & 0x80000) *(i32 *)(nb + 20) = stride * 256;   /* DDSD_LINEARSIZE */
            ((void (*)(void *))0x8D6658)(buf);
            *pb = buf = nb; size = ns; h = 1024;
        }
    }
    f2_h = h;
    for (int j = 0; j < NJOB; j++) {
        int bx = njobs[j].ux / 4, by = njobs[j].uy / 4, ok = 1;
        if (njobs[j].ux + 44 > w || njobs[j].uy + 44 > h) continue;
        for (int y = 0; y < 11 && ok; y++) for (int x = 0; x < 11 && ok; x++) ok = blk_clear(buf + 128 + (by + y) * stride + (bx + x) * 16);
        if (!ok) continue;
        for (int y = 0; y < 11; y++) for (int x = 0; x < 11; x++) {
            pk_put(buf + 128 + (by + y) * stride + (bx + x) * 16, NJOB_DXT(j) + (y * 11 + x) * 10, 0);
        }
        jplaced[j] = 1;
    }
    /* TEST25: lobby icons of the 6 new colours, 7x7 blocks each at ci_xy[k] (TEST50c: moved off the Elvish rune area that
       Keaton's Font2 fills, to cells empty in Steam's, the packed and her Font2 and outside every K2UVSpecialFontTable entry) */
    ci_placed = 0;
    for (int k = 0; k < NCI; k++) {
        if (ci_xy[k][0] + 28 > w || ci_xy[k][1] + 28 > h) continue;
        int bx = ci_xy[k][0] / 4, by = ci_xy[k][1] / 4, ok = 1;
        for (int y = 0; y < 7 && ok; y++) for (int x = 0; x < 7 && ok; x++) ok = blk_clear(buf + 128 + (by + y) * stride + (bx + x) * 16);
        if (!ok) continue;
        for (int y = 0; y < 7; y++) for (int x = 0; x < 7; x++) { unsigned char *o = buf + 128 + (by + y) * stride + (bx + x) * 16; for (int q = 0; q < 16; q++) o[q] = ci_dxt[k][y * 7 + x][q]; }
        ci_placed |= 1 << k;
    }
    /* v1.3 Fire at Will ability icon (36x36) and its greyed 'not usable' copy */
    afw_placed = 0;
    for (int g = 0; g < 2; g++) {
        int bx = (g ? AFW_GX : AFW_UX) / 4, by = (g ? AFW_GY : AFW_UY) / 4, ok = 1;
        for (int y = 0; y < 9 && ok; y++) for (int x = 0; x < 9 && ok; x++) ok = blk_clear(buf + 128 + (by + y) * stride + (bx + x) * 16);
        if (!ok) break;
        for (int y = 0; y < 9; y++) for (int x = 0; x < 9; x++) pk_put(buf + 128 + (by + y) * stride + (bx + x) * 16, ABIL_DXT + (y * 9 + x) * 10, g);
        afw_placed = g + 1;
    }
    wc_placed = 0;
    for (int g = 0; g < 2 && h >= WC_UY + 36; g++) {
        int bx = (g ? WC_GX : WC_UX) / 4, by = (g ? WC_GY : WC_UY) / 4, ok = 1;
        for (int y = 0; y < 9 && ok; y++) for (int x = 0; x < 9 && ok; x++) ok = blk_clear(buf + 128 + (by + y) * stride + (bx + x) * 16);
        if (!ok) break;
        for (int y = 0; y < 9; y++) for (int x = 0; x < 9; x++) pk_put(buf + 128 + (by + y) * stride + (bx + x) * 16, wc_dxt + (y * 9 + x) * 10, g);
        wc_placed = g + 1;
    }
    ea_placed = 0;
    for (int g = 0; g < 2 && h >= EA_UY + 36; g++) {
        int bx = (g ? EA_GX : EA_UX) / 4, by = (g ? EA_GY : EA_UY) / 4, ok = 1;
        for (int y = 0; y < 9 && ok; y++) for (int x = 0; x < 9 && ok; x++) ok = blk_clear(buf + 128 + (by + y) * stride + (bx + x) * 16);
        if (!ok) break;
        for (int y = 0; y < 9; y++) for (int x = 0; x < 9; x++) pk_put(buf + 128 + (by + y) * stride + (bx + x) * 16, ea_dxt + (y * 9 + x) * 10, g);
        ea_placed = g + 1;
    }
    return size;
}
/* UV ids 600.. for the job tree (table 0xA76190 of 0x1C-byte entries, count 0xA7618C; texture handle from HARPOON's entry 106) */
static void uv_setup(void)
{
    void ***tp = (void ***)0xA76190; int *cnt = (int *)0xA7618C;
    if (!*tp || *cnt <= 106 || !(*tp)[106]) return;
    int need = 600 + NJOB;
    if (*cnt < need) {
        void **nt = ((void **(*)(u32))0x91668F)(need * 4);
        if (!nt) return;
        for (int i = 0; i < need; i++) nt[i] = i < *cnt ? (*tp)[i] : 0;
        ((void (*)(void *))0x916674)(*tp);
        *tp = nt; *cnt = need;
    }
    i32 tex = *(i32 *)(*tp)[106];
    /* v1.3 Fire at Will: ability UV ids 10 (_UVID_ABILITY_POUR_OIL, a 0,0,0,0 dummy) and 46 (its NOT_ variant) -> our icons */
    for (int g = 0; g < afw_placed && (*tp)[8]; g++) {
        int id = g ? 46 : 10;
        i32 *e = (i32 *)(*tp)[id], *ref = (i32 *)(*tp)[8];
        if (!e) { e = G_NEW(0x1c); if (!e) break; (*tp)[id] = e; }
        int x1 = g ? AFW_GX : AFW_UX, y1 = g ? AFW_GY : AFW_UY;
        e[0] = ref[0]; e[1] = ref[1]; e[2] = ref[2];
        ((float *)e)[3] = (float)x1 / 1024.0f; ((float *)e)[4] = (float)(y1 + 36) / (float)f2_h;   /* Test 53: sheet height */
        ((float *)e)[5] = (float)(x1 + 36) / 1024.0f; ((float *)e)[6] = (float)y1 / (float)f2_h;
    }
    /* Test 53 War Cry: ability UV ids 14 (_UVID_ABILITY_FIREPOT_DIRIGIBLE, a dummy) and 50 (its NOT_ variant) */
    for (int g = 0; g < wc_placed && (*tp)[8]; g++) {
        int id = g ? 50 : 14;
        i32 *e = (i32 *)(*tp)[id], *ref = (i32 *)(*tp)[8];
        if (!e) { e = G_NEW(0x1c); if (!e) break; (*tp)[id] = e; }
        int x1 = g ? WC_GX : WC_UX, y1 = g ? WC_GY : WC_UY;
        e[0] = ref[0]; e[1] = ref[1]; e[2] = ref[2];
        ((float *)e)[3] = (float)x1 / 1024.0f; ((float *)e)[4] = (float)(y1 + 36) / (float)f2_h;
        ((float *)e)[5] = (float)(x1 + 36) / 1024.0f; ((float *)e)[6] = (float)y1 / (float)f2_h;
    }
    /* Test 55 Elemental Assault: ability UV ids 20 (_UVID_ABILITY_H_NULL, a dummy) and 56 (its NOT_ variant) */
    for (int g = 0; g < ea_placed && (*tp)[8]; g++) {
        int id = g ? 56 : 20;
        i32 *e = (i32 *)(*tp)[id], *ref = (i32 *)(*tp)[8];
        if (!e) { e = G_NEW(0x1c); if (!e) break; (*tp)[id] = e; }
        int x1 = g ? EA_GX : EA_UX, y1 = g ? EA_GY : EA_UY;
        e[0] = ref[0]; e[1] = ref[1]; e[2] = ref[2];
        ((float *)e)[3] = (float)x1 / 1024.0f; ((float *)e)[4] = (float)(y1 + 36) / (float)f2_h;
        ((float *)e)[5] = (float)(x1 + 36) / 1024.0f; ((float *)e)[6] = (float)y1 / (float)f2_h;
    }
    for (int j = 0; j < NJOB; j++) {
        if (!jplaced[j]) continue;
        i32 *e = (i32 *)(*tp)[600 + j];
        if (!e) { e = G_NEW(0x1c); if (!e) return; (*tp)[600 + j] = e; e[0] = 0; }
        int x1 = njobs[j].ux, y1 = njobs[j].uy;
        e[0] = tex; e[1] = 43; e[2] = 42;
        ((float *)e)[3] = (float)x1 / 1024.0f; ((float *)e)[4] = (float)(y1 + 41) / (float)f2_h;   /* Test 53: sheet height */
        ((float *)e)[5] = (float)(x1 + 42) / 1024.0f; ((float *)e)[6] = (float)y1 / (float)f2_h;
        juv[j] = 600 + j;
    }
}
/* inline icon tokens "@(J_Dwarf)" ... used by the job header and the barracks list (after K2UVSpecialFontTable.txt loads) */
void sfont_reg(void *font)
{
    if (!font) return;
    for (int j = 0; j < NJOB; j++) {
        i32 r[4] = { njobs[j].ux, njobs[j].uy, njobs[j].ux + 42, njobs[j].uy + 41 };
        ((void (TC *)(void *, const char *, i32 *))0x74B0E0)(font, njobs[j].tok, r);
    }
    { i32 r[4] = { AFW_UX, AFW_UY, AFW_UX + 36, AFW_UY + 36 }; ((void (TC *)(void *, const char *, i32 *))0x74B0E0)(font, "(FireAtWill)", r); }
    { i32 r[4] = { WC_UX, WC_UY, WC_UX + 36, WC_UY + 36 }; ((void (TC *)(void *, const char *, i32 *))0x74B0E0)(font, "(WarCry)", r); }   /* Test 53 */
    { i32 r[4] = { EA_UX, EA_UY, EA_UX + 36, EA_UY + 36 }; ((void (TC *)(void *, const char *, i32 *))0x74B0E0)(font, ea_tg + 1, r); }   /* Test 55 */
    for (int k = 0; k < NCI; k++) { i32 r[4] = { ci_xy[k][0], ci_xy[k][1], ci_xy[k][0] + 28, ci_xy[k][1] + 28 }; ((void (TC *)(void *, const char *, i32 *))0x74B0E0)(font, ci_tok[k], r); }   /* TEST25 */
}
/* ---- Test 55c (USER 2026-12-15 16:06, Swipes' screenshots: the Javelineers' / Heavy Maulers' troop screens show only the leader -
   "there's no unit ... we need the barracks previews as well"). The 2D formation (K2UI2DFormation, SetupUnitPreviewSlot 0x7125D0)
   draws the soldiers as Data\Interface\Body\<name>_<look>_Bdy pictures in the body rectangle of UnitUVInfo row
   UnitUVID[soldier type][look]; how many and where comes from a per-type layout (GetSpecialPreviewDataTable 0x713F10, types 1-67 by
   a byte table) - none for the Javelineer (9) or the new soldier types 69-73, so no soldiers were drawn.
   - bfb_lay (0x713F19): types 9 and 69+ take the layout of their class (nch_case: 9 -> archers, 69 -> archers, 70 -> knights,
     71 -> dark elf fighters, 72 -> infantry, 73 -> the dwarf's).
   - pictures: scripts/tools/barracks_pics.py renders each new troop in each look it can wear with its own weapons (assets/body):
     UV_BFB_JAVELIN / _MAULER / _SERGEANT (human looks 0-12), _SANDSTALKER (orc 0-8), _SPELLSWORD (elf 0-7), and the Elf Rangers'
     light-elf looks 8-10 as UV_DU_DARK_ARCHER_8-10 (their soldiers are Dark Elf Archers, type 17, whose own looks are 0-1).
     bfb_name (0x81C8D0, oa_names): the body name of 9 / 69-72 is ours (portraits stay the source character's).
   - bfb_uv: one UnitUVInfo row per troop appended (body rectangle and feet from net/bfb_rect.inc - Test 55g; portrait rectangle =
     its source character's), UnitUVID[type][those looks] -> that row. bfb_pic (0x81C680, enca_pic): a PORTRAIT asked for one of
     those looks the source character has no portrait of -> the source's first look, as the game's own fallback did before. */
struct bfb_u { short type, src, v0, v1; const char *name; };
static struct bfb_u bfb_t[] __attribute__((section(".kt2_d"))) = {   /* Test 60: out of .rodata (full) */
    { 9, 3, 0, 12, "UV_BFB_JAVELIN" }, { 69, 25, 0, 8, "UV_BFB_SANDSTALKER" }, { 70, 10, 0, 12, "UV_BFB_MAULER" },
    { 71, 18, 0, 7, "UV_BFB_SPELLSWORD" }, { 72, 1, 0, 12, "UV_BFB_SERGEANT" }, { 17, 17, 8, 13, 0 },
    { 53, 53, 3, 4, 0 },     /* Battle Harness: the Dwarf's look 3 (game picture name UV_HU_HERO_DWARF_3_Bdy; row 114 had no body picture) */
    { 74, 53, 5, 5, 0 },     /* Thane (hero 74, look 5): UV_HU_HERO_DWARF_5_Bdy / _Prt (nch_src), portrait rectangle the dwarf's look 3 */
    { HK_CH, 49, 3, 5, "UV_BFB_HIGHKNIGHT" },     /* Arein High Knights (soldier type 75) in their looks 3-5; portraits the Dark Elf Guard's */
    /* Test 58b (USER 2026-12-17 17:21: the Elf Warriors' new looks showed no soldiers): their soldiers are type 45 (Human Elf Leader),
       looks 3-8 had no body picture. The game's own name (UV_HU_HERO_ELF_LEADER_<look>_Bdy); looks 3 / 4 keep their own portrait
       rectangle (game rows 111 / 112 - campaign leaders wear them), 5-8 the first look's */
    { 45, 45, 3, 3, 0 }, { 45, 45, 4, 4, 0 }, { 45, 45, 5, 8, 0 },
    { 53, 53, 6, 6, 0 },     /* Test 60: the Dwarf's look 6, the Worn Battle Harness (UV_HU_HERO_DWARF_6_Bdy / _Prt), its own rectangle (the beard) */
    { TK_CH, 16, 0, 1, "UV_BFB_TANK" },
    { SC_CH, 30, 0, 1, "UV_BFB_SCORPCAT" } };   /* USER 2026-12-20: Scorpion Catapult (soldier type 79) in looks 0-1 (as the tank); portrait rectangle the Scorpion's */   /* USER 2026-12-18: Dwarf Battle Tank (soldier type 76) in its looks 0-1 (Test 61b: the Barracks shows look 0 - "Can't open file UV_BFB_TANK_0_Bdy.dds", the mortar man drawn instead); portrait rectangle the catapult's */
#define BFB_N ((int)(sizeof(bfb_t) / sizeof(bfb_t[0])))
#include "bfb_rect.inc"   /* Test 55g (USER 2026-12-16: previews "as if they are laying down"): w, h, feet x, y per bfb_t entry */
_Static_assert(sizeof(bfb_rect) / sizeof(bfb_rect[0]) == sizeof(bfb_t) / sizeof(bfb_t[0]), "bfb_rect.inc out of step with bfb_t");
KTEXT __attribute__((noinline)) static int uvid(int t, int v)   /* UnitUVID[t][v] as the game's 0x7ACF50, -1 out of range */
{
    char *tab = *(char **)(0xA75198 + 0x5d4);
    if (!tab || !*(char **)tab || t < 0 || t >= *(i32 *)(tab + 4) || v < 0 || v > 16) return -1;
    return *(i32 *)(*(char **)tab + t * 0x48 + 4 + v * 4);
}
KTEXT __attribute__((noinline)) static int uv_first(int t, int below)   /* first look < below of type t with an entry, -1 none */
{
    for (int v = 0; v < below && v < 17; v++) if (uvid(t, v) >= 0) return v;
    return -1;
}
KTEXT __attribute__((noinline)) void bfb_uv(void)
{
    char *tab = *(char **)(0xA75198 + 0x5d4), *ui = *(char **)(0xA75198 + 0x5d8);
    if (!tab || !*(char **)tab || !ui || !*(char **)ui) return;
    static char *blk __attribute__((section(".data"))); static int r0 __attribute__((section(".data")));
    char *o = *(char **)ui; int c = *(i32 *)(ui + 4);
    if (o != blk) {                                                       /* not in this block yet (first time, or tables reloaded) */
        char *m = ((char *(*)(unsigned))0x8D664F)((unsigned)(c + BFB_N) * 0x24);
        if (!m) return;
        for (int i = 0; i < c * 0x24; i++) m[i] = o[i];
        for (int k = 0; k < BFB_N; k++) {
            i32 *r = (i32 *)(m + (c + k) * 0x24);
            int sv = uv_first(bfb_t[k].src, bfb_t[k].type == 17 ? 8 : 17), sr = sv >= 0 ? uvid(bfb_t[k].src, sv) : -1;
            if ((bfb_t[k].type == 53 || bfb_t[k].type == TH_CH) && uvid(53, 3) >= 0) sr = uvid(53, 3);   /* Battle Harness / Thane: the portrait rectangle of the dwarf's own look 3 */
            if (bfb_t[k].type == 45 && uvid(45, bfb_t[k].v0) >= 0) sr = uvid(45, bfb_t[k].v0);   /* Test 58b: the elf leader's looks 3 / 4 keep their portrait rectangle */
            for (int i = 1; i < 5; i++) r[i] = sr >= 0 && sr < c ? ((i32 *)(o + sr * 0x24))[i] : 0;
            r[0] = c + k;   /* Test 55g: the body rectangle (top-left w x h of the picture) and feet, from barracks_pics.py */
            for (int i = 0; i < 4; i++) r[5 + i] = bfb_rect[k][i];
        }
        *(char **)ui = m; *(i32 *)(ui + 4) = c + BFB_N; blk = m; r0 = c;  /* the old block is left alone (as enca_uv) */
    }
    for (int k = 0; k < BFB_N; k++)
        for (int v = bfb_t[k].v0; v <= bfb_t[k].v1; v++)
            if (bfb_t[k].type < *(i32 *)(tab + 4)) *(i32 *)(*(char **)tab + bfb_t[k].type * 0x48 + 4 + v * 4) = r0 + k;
}
/* Test 64f (USER 2026-12-19 20:27, screenshot: Elf Rangers drawn as the game's Dark Elf Archers in the troop screen): the formation
   preview (SetupUnitPreviewSlot 0x7125D0) looks up UnitUVID[soldier type][look] and, finding no entry, falls back to the type's first
   look with one - Elf Rangers (type 17, looks 8-13) -> the Dark Elf Archer's look 0. bfb_uv fills those entries, but only runs from
   skill_fix (battle loops, title state 5); a menu that reloads the tables without passing there saw them empty. Now every preview
   slot runs bfb_uv first (idempotent; copies the UV block only when the table block is new). */
KT2 __attribute__((naked, used)) void bfb_prev(void)   /* 0x7125D0, bytes 558bec83ec4c */
{ __asm__("pushal\n\tcall bfb_uv\n\tpopal\n\tpushl %ebp\n\tmovl %esp, %ebp\n\tsubl $0x4c, %esp\n\tpushl $0x7125D6\n\tret"); }
KTEXT __attribute__((noinline)) const char *bfb_name(int type, int kind)
{
    if (!kind) return 0;
#pragma nounroll   /* Battle Harness: + type 53 made these loops a 64-entry jump table in the full .rodata */
    for (int k = 0; k < BFB_N; k++) if (bfb_t[k].type == type) return bfb_t[k].name;
    return 0;
}
KTEXT __attribute__((noinline)) void bfb_pic(i32 *a)   /* 0x81C680 args {type, look, kind}: portraits of our looks -> the source's */
{
    /* Thane: his own pictures UV_HU_HERO_DWARF_5_Prt / _Bdy whatever look is asked - Test 58 (USER 2026-12-17: "his portrait in army
       selection showed up as one of the default dwarf portraits": the army picker asks for look 0 -> the game's hooded dwarf) */
    if (a[0] == TH_CH) { a[1] = 5; return; }
    if (a[2]) return;
#pragma nounroll
    for (int k = 0; k < BFB_N; k++) {
        if (bfb_t[k].type != a[0]) continue;
        int lim = bfb_t[k].type == 17 ? 8 : bfb_t[k].type == 45 ? 5 : 17, src = bfb_t[k].src;   /* 58b: 45 has portraits 0-4 */
        if (a[1] >= lim || uvid(src, a[1]) < 0) { int f = uv_first(src, lim); if (f >= 0) a[1] = f; }   /* sources 3 25 10 18 1 untouched; 17 below 8 */
        return;
    }
}
static int job_base(int j) { return (j >= JOB0 && j < JOB0 + NJOB) ? njobs[j - JOB0].base : j; }
static void jobs_troops(void);
void jobs_inject(void)
{
    jobs_troops();
    uv_setup();
#ifdef KUF_ENCA
    enca_uv();                                 /* E build: barracks pictures for Encablossa troops (also for armies made earlier) */
#endif
    bfb_uv();                                  /* Test 55c: barracks pictures for the new troops */
}

/* v88: a troop keeps its formation (troop +0x3c width, +0x40 depth; set from TroopInfo by 0x7A8490 only when the troop is
   created), so a job change to a custom job kept 5x5. Force the custom job's formation on every troop of the 3 army sets.
   v93: Dwarves made with v85-v92 (job 15, Dwarf soldiers) move to job 56; slot 15 is the cut Harpoon again. */
static void jobs_troops(void)
{
    if (!jobs_rows) return;
    char *prof = ((char *(*)(void))0x4372D0)();
    if (!prof) return;
    for (int set = 0; set < 3; set++) {
        void *vec = prof + 0x1dc + set * 0x3c + 0x30;
        int n = ((int (TC*)(void*))0x6B1D30)(vec);
        for (int i = 1; i < n && i < 16; i++) {
            char **pp = ((char **(TC*)(void*,int))0x554050)(vec, i);
            char *t = pp ? *pp : 0;
            if (!t) continue;
            int job = *(i32 *)(t + 0x48);
            if (job == 15) { *(i32 *)(t + 0x48) = job = 56; }
            if (job < JOB0 || job >= JOB0 + NJOB) continue;
            int c = 5, d = 5;
            for (int k = 0; k < 32 && njob_ti[job - JOB0][k][0] >= 0; k++) {
                if (njob_ti[job - JOB0][k][0] == 27) c = njob_ti[job - JOB0][k][1];
                if (njob_ti[job - JOB0][k][0] == 28) d = njob_ti[job - JOB0][k][1];
            }
            *(i32 *)(t + 0x3c) = c; *(i32 *)(t + 0x40) = d;
        }
    }
}

/* ---- v94: co-op support choice (host, Create Game "Support" row in Co-op; 0 = the mission's own).
   The stage loader's fopen (0x51A7AD, full loader 0x51A6C0) -> stg_fopen: for the co-op mission being started, every
   player-owned (+0x24 == 0) support placement except the mission-critical Battaloon (17) / Bone Dragon (34) becomes the chosen
   kind (human or Dark Legion version by the original's race), at least the mission's co-op level, with job skills.
   Placement: +0x5b level, +0x80 4x{skill,level}, +0x194 soldier char, +0x196 look, +0x198/+0x19c formation, +0x1c4 job,
   +0x1c8 troop type. The troop keeps its id, so the mission script still finds it. ---- */
int coop_sup;
/* ---- v95: network co-op (2 players, lobby Game Type Co-op). The host plays the mission as in solo co-op; P2 plays a free slot
   of the mission (stage slot type 0) with their own MP army at the mission's co-op level, allied with the host. Everything
   that changes the stage file happens here, identically on both PCs (same file + host's choices from the START packet). ---- */
static int coop_p2slot = -1;
int coop_net(void)
{
    u32 m = *(u32 *)0xAE1808;
    return net_nplayers >= 2 && want_mode == 2 && m >= 100 && m < 100 + COOP_N && *(unsigned char *)0xAE1BF1;
}
int coop_is_p2(void) { return coop_net() && net_local_slot > 0; }
int net_is_spec(void) { return net_spec && net_nplayers >= 2; }   /* v96 */
static signed char inv_st[6] = { -1, -1, -1, -1, -1, -1 };   /* v100: Invasion extra players -> free stage slots */
static int ls_stage(int s) { if (s >= 0 && s < 6 && inv_st[s] >= 0) return inv_st[s]; return (coop_net() && s == 1 && coop_p2slot > 0) ? coop_p2slot : s; }
int ls_p2stage(void) { return ls_stage(1); }
static int ls_lobby_of(int st) { for (int s = 0; s < 6; s++) if (ls_stage(s) == st) return s; return -1; }
static const signed char sup_jobs[5][2] = { {-1,-1}, {12,31}, {9,32}, {13,30}, {14,29} };   /* human, dark legion */
/* v94 list: the jobs the Create Game "Support" option may replace in a mission (and its choices, sup_jobs) */
/* TEST42 (USER 2026-12-09: "mortars being a support unit again - remember we fixed that ... mortars are a ground unit controlled
   normally"): the v1.5.1 rule (below, 2026-11-27) had not reached this list, so the host's Support choice still replaced the
   host's mission Mortars (13), Ballistas (14), Catapults (16) and Scorpions (29). Now only the real support kinds the choice
   offers: Storm Rider 9, Bomber Wing 12, Swamp Mammoth 30, Dirigible 31, Wyvern 32 (Battaloon 17 / Bone Dragon 34 never). */
static int is_sup94(int j) { return j == 9 || j == 12 || (j >= 30 && j <= 32); }
/* v1.5.1 (USER 2026-11-27: "mortars, catapults and ballista are normal ground units"): a support troop is what the game itself
   calls one - the job's troop type (0x583F60, new jobs mapped to their base) with the game's support flag (0x5839F0), the same
   test the Battle Order screen uses for the yellow slot: Storm Rider, Bomber Wing, Battaloon, Swamp Mammoth, Dirigible, Wyvern
   and Bone Dragon. Used by the co-op army rules (send trimming, P2's support copy, extra support placements). */
static int is_sup(int j)
{
    if (j < 0 || j > 255) return 0;
    int ty = ((int (*)(int))0x583F60)(j);
    return ((unsigned char (*)(int))0x5839F0)(ty) & 1;
}
static const signed char sup_sk[64][4] = {   /* skill id, weight % (2 skills) */
    [9] = {3,50,2,50}, [12] = {6,60,4,40}, [13] = {6,60,1,40}, [14] = {4,60,1,40},
    [29] = {7,70,0,30}, [30] = {7,70,0,30}, [31] = {7,60,8,40}, [32] = {7,60,3,40} };
static unsigned char *stg_buf;
/* TEST16 (USER 2026-11-14: in co-op the armies were well above the enemies, e.g. Gerald 7: Gerald 28, troops 26 against enemies
   of 6-14 - the Crusaders levels came from a fixed curve. "roughly matched to the average level maybe plus 2 or 3"; "upgrade
   troops where possible based on their level"; enemies keep +15% with a second player).
   Crusaders co-op missions: army level = median level of the enemy troops in the mission's own stage file (computer slots on
   another team; the median ignores the few boss troops) + 2, hero +2 on top. Same file on both PCs -> same level.
   Upgrades: down the promotion tree while the level covers the sum of the new job's skill requirements (JobInfo). */
static int coop_p1min __attribute__((section(".data")));
KTEXT static int up_lv(int j, int lv)
{
    for (int g = 0; g < 4; g++) {
        int n = -1;
        switch (j) {
        case 0:  if (lv >= 10) n = 1;  break;   /* Archer -> Longbow (Melee 3, Ranged 7) */
        case 2:  if (lv >= 10) n = 4;  break;   /* Infantry -> H.Infantry (Melee 10) */
        case 4:  if (lv >= 15) n = 5;  break;   /* H.Infantry -> Knight (Melee 15) */
        case 7:  if (lv >= 17) n = 8;  break;   /* Cavalry -> H.Cavalry (7+5+5) */
        /* H.Cavalry stays: Storm Riders are a support troop (USER: Heavy Cavalry far more useful late on) */
        case 10: if (lv >= 13) n = 11; break;   /* Sapper -> PyroTech (4+4+5) */
        case 20: if (lv >= 7)  n = 21; break;   /* D.Fighter -> D.Knight (Melee 7) */
        case 23: if (lv >= 5)  n = 26; break;   /* O.Infantry -> Orc Axemen (2+3) */
        /* Orc Axemen stay: Orc Heavy are too slow (USER 2026-11-15: Lucretia 4 cavalry part nigh impossible) */
        case 24: if (lv >= 17) n = 25; break;   /* O.Rider -> Orc H.Rider (5+5+7) */
        }
        if (n < 0) break;
        j = n;
    }
    return j;
}
static int add_sk __attribute__((section(".data")));
/* USER 2026-11-25 (Keaton: Walter 5's archers have Fire and Holy 25 but no Melee/Ranged -> only the minimum 10 damage on a
   Wyvern; USER: "the host units lost their base skills ... make sure all those skills are enabled, and for player 2 keep their
   existing skills just level them appropriately"). Network battles run the Live rules, under which the troop set-up (0x56B9A0)
   gives a human player's troops only the skills in their placement - the job's own skills (0x4A23E0: TroopInfo auto-skill row,
   level = troop level x rate) are only given to computer troops (sk_live_c). job_sk gives a placement its job's skills the same
   way, on the stage data, so every PC gets the same: a job skill it already has is raised to the job's level if lower; add_sk
   also adds the missing ones (free slot first, else in place of the lowest non-job skill). Returns the number changed. */
KTEXT static int job_sk(unsigned char *P, int lv)
{
    int j = *(short *)(P + 0x1c4), ch = 0;
    char *ti = ((char *(TC *)(void *))0x4A2940)((void *)0xA75198);
    if (!ti || !*(char **)(ti + 8) || j < 0 || j > 55 || lv < 1) return 0;   /* our own jobs (56+) have no auto-skill row */
    char *row = ((char *(TC *)(void *, int))0x4A2920)(ti, j);
    i32 *sk = (i32 *)(P + 0x80), id[3]; int nv[3], nj = 0;
    for (int q = 0; q < 3; q++) {
        int s = *(i32 *)(row + 4 + q * 4); if (s < 0) break;
        int v = (int)((float)lv * *(float *)(row + 0x10 + q * 4)); if (v < 1) continue; if (v > 99) v = 99;   /* rate 0: nothing, as 0x4A23E0 */
        id[nj] = s; nv[nj++] = v;
    }
    for (int q = 0; q < nj; q++) {
        int k = 0; while (k < 4 && sk[k * 2] != id[q]) k++;
        if (k < 4) { if (sk[k * 2 + 1] < nv[q]) { sk[k * 2 + 1] = nv[q]; ch++; } continue; }
        if (!add_sk) continue;
        k = 0; while (k < 4 && sk[k * 2] >= 0) k++;
        if (k == 4) {                                    /* full: replace the lowest skill that is not one of the job's */
            int lo = -1;
            for (int m = 0; m < 4; m++) { int isj = 0; for (int r = 0; r < nj; r++) if (sk[m * 2] == id[r]) isj = 1;
                                          if (!isj && (lo < 0 || sk[m * 2 + 1] < sk[lo * 2 + 1])) lo = m; }
            if (lo < 0) continue;
            k = lo;
        }
        sk[k * 2] = id[q]; sk[k * 2 + 1] = nv[q]; ch++;
    }
    return ch;
}
/* v1.5.1 test 23 (USER 2026-12-06, Kendal's final mission): the Encablossa stalks (job 42) are structures, not troops. E1130 (Kendal 17) and X3130 (Regnier 14) have 30 stalks at level 6 / 10 next to 25 Encablossa at 33, so the median
   counted the stalks and came out at 10 / 14: the players' army went to 12 / 16 against level-33 Encablossa (the original
   gives them 33). Stalks are left out of the median and keep their own level (not raised to the players' hero + 3). Walls
   (35 / 41) are unchanged. */
KTEXT static int is_struct(unsigned char *t) { return *(short *)(t + 0x1c4) == 42; }
KTEXT static int med_enemy(unsigned char *b)
{
    unsigned char *H = b + 8;
    u32 cnt = *(u32 *)(b + 584);
    int h[100], n = 0;
    for (int i = 0; i < 100; i++) h[i] = 0;
    for (u32 i = 0; i < cnt && i < 1000; i++) {
        unsigned char *t = b + 588 + i * 548; int o = t[0x24], l = t[0x5b];
        if (o < 8 && H[o] >= 3 && H[o] <= 5 && H[8 + o] != H[8] && l > 0 && l < 100 && !is_struct(t)) { h[l]++; n++; }
    }
    if (!n) return 0;
    for (int l = 1, c = 0; l < 100; l++) { c += h[l]; if (c * 2 >= n) return l; }
    return 0;
}
static unsigned char *ct_buf;
KTEXT int coop_tgt_lv(int idx)
{
    static int ci = -1, cl = 0;
    if (idx < 0 || idx >= COOP_N) return 1;
    if (!coop_rt[idx]) return coop_lvtab[idx];
    if (ci == idx) return cl;
    int lv = coop_lvtab[idx], m = 0;
    char p[48]; SPRINTF(p, "Data\\Mission\\%s.stg", coopf[idx]);
    void *f = C_FOPEN(p, "rb");
    if (f) {
        if (!ct_buf) ct_buf = G_NEW(0x80000);
        u32 n = 0, r;
        if (ct_buf) while (n < 0x80000 && (r = C_FREAD(ct_buf + n, 1, 0x80000 - n, f)) > 0) n += r;
        C_FCLOSE(f);
        if (ct_buf && n >= 592 && n < 0x80000 && *(i32 *)ct_buf == 0x3E9) m = med_enemy(ct_buf);
    }
    if (m > 0) { lv = m + 2; if (lv > 97) lv = 97; }
    ls_log("co-op level: %s enemies median %d -> army level %d (curve %d)", (int)coopf[idx], m, lv, (int)coop_lvtab[idx]);
    ci = idx; cl = lv;
    return lv;
}
/* TEST29 (USER: custom troops in the Invasion randomiser): soldier table entry {char, look min, look max} of a job. The game's
   table 0xA4A120 has the 56 original jobs only (kuf.asm copies it to jobsold + the new jobs); reading it for 56+ gave other
   data - a Lich troop got Gerald (char 32) as soldiers: wrong model, its equipment did not fit (crash), could not be killed. */
KTEXT __attribute__((noinline)) static int jsold(int j, int f)
{
    if (j >= JOB0 && j < JOB0 + NJOB) return f == 0 ? njobs[j - JOB0].ch : 0;
    if (j < 0 || j >= 56) return 0;
    return *(i32 *)(0xA4A120 + j * 12 + f * 4);
}
KTEXT __attribute__((noinline)) static void stg_setjob(unsigned char *t, int nj)
{
    char **to = *(char ***)(0xA75198 + 0x5a0);
    if (!to || !to[0] || !to[1]) return;
    int oj = *(short *)(t + 0x1c4);
    *(short *)(t + 0x1c4) = (short)nj;
    *(short *)(t + 0x194) = (short)jsold(nj, 0);
    *(short *)(t + 0x196) = (short)jsold(nj, 1);
    unsigned char *b = (unsigned char *)to[1] + nj * 0x14;
    *(i32 *)(t + 0x198) = b[0xD]; *(i32 *)(t + 0x19c) = b[0xE];
    *(i32 *)(t + 0x1c8) = *(i32 *)(to[0] + nj * 0x60 + 4);
    /* test 21 (Invasion only; co-op untouched): the record's race byte (+0x51 -> troop +0x18F0: 0 human, 1 orc, 2 dark elf,
       3 undead, 4 Encablossa, 5 human air, 6 beasts, 7-9 elementals) is stored in the file, not worked out when it loads - give
       it the new job's (0x583500, which maps our new jobs to their base job) */
    if (want_mode == 1) t[0x51] = (unsigned char)((int (*)(int))0x583500)(nj);
    /* TEST24 (USER: story heroes / officers missing in co-op): only a troop led by its job's plain leader gets the new job's
       plain leader; a named leader (story hero, officer) stays */
    if (t[0x58] && oj >= 0 && oj < JOB0 + NJOB && t[0x58] == (unsigned char)jsold(oj, 0)) {   /* Test 51: job 65 */
        t[0x58] = (unsigned char)jsold(nj, 0);   /* TEST30: Ogre troops keep the leader's look (look 1 of char 26 is not loaded in network battles) */
    }
}
int coop_army_lv;   /* TEST23: original-campaign co-op army level for both players (0 = use coop_tgt_lv) */
u32 coop_stg_crc;   /* v98c: checksum of the co-op stage file as installed (host sends it with its army) */
int ls_is_net(void);
void ls_hdr_colours(unsigned char *M);
/* USER 2026-11-26: the host's mission troops (stage slot 0) in co-op, network and solo alike - the hero's own troop keeps its
   earlier mission's troop, and every troop gets its job's look. Returns the number of troops changed. */
KTEXT static int coop_looks(u32 map, u32 cnt)
{
    int lk = 0;
    for (u32 i = 0; i < cnt; i++) {
        unsigned char *t = stg_buf + 588 + i * 548;
        int j = *(short *)(t + 0x1c4);
        if (t[0x24] != 0 || j < 0 || j > 34) continue;
              /* USER 2026-11-26 ("strange for walter to have paladins on walter 3 then knights on walter 5 - he should keep paladins
           from 3 onwards"): a hero's own troop never drops back to a lower troop than in an earlier mission of the same
           campaign - it takes that mission's troop (job, soldier type, look). From the mission files: Walter 2 H.Infantry
           (Walter 1), Walter 5 Paladins (Walter 3/4), Rupert 5/6 H.Infantry (Rupert 4), Urukubarr 4 heavy orc infantry
           (Urukubarr 3), Morene 4 Dark Knights (Morene 3). */
        if (t[0x25]) {
            static const struct { char f[5]; signed char j, ut, lk; } hc[6] = {
                {"4020", 4, 1, 2}, {"4070", 6, 13, 0}, {"1050", 4, 1, 2}, {"1060", 4, 1, 2}, {"2030", 27, 25, 2}, {"5060", 21, 18, 5} };
            for (int q = 0; q < 6; q++) if (ieq(coopf[map - 100], hc[q].f) && j != hc[q].j) {
                stg_setjob(t, hc[q].j); *(short *)(t + 0x194) = hc[q].ut; *(short *)(t + 0x196) = hc[q].lk;
                ls_log("co-op: the hero's own troop keeps its earlier troop - job %d -> %d", j, hc[q].j, 0, 0); lk++;
            }
        }
        /* USER 2026-11-26 ("units are upgraded but they have the wrong looks ... basic infantry holding a 2 handed sword"):
           many mission troops carry soldier look 0 (the plain C_HU_NR body) whatever their job - in single player the
           player's troops come from the saved army instead. A troop of its job's own soldier type gets at least the job's
           look (0xA4A120: Knight / H.Cavalry 3 = full plate, Longbow 1, Cavalry 1, D.Knight 1, orc heavies 2). */
        { int jj = *(short *)(t + 0x1c4);
          if (jj >= 0 && jj < 56 && *(short *)(t + 0x194) == jsold(jj, 0) && *(short *)(t + 0x196) < jsold(jj, 1)) {
              *(short *)(t + 0x196) = (short)jsold(jj, 1); lk++; } }
    }
    if (lk) ls_log("co-op: %d host troops given their job's look / earlier troop", lk, 0, 0, 0);
    return lk;
}
/* v98: network Versus / Invasion: put the lobby colours into the stage file's header (see ls_hdr_colours) */
/* v100 (USER): Invasion maps take one more player (Ruin 2 -> 3, IceStorm 3 -> 4). Each extra lobby player gets a free stage slot
   (type 0 -> 2 remote human, the human players' team group) with copies of the last human slot's start placements (new ids,
   moved 600 units), which ls_army then fills from that player's army. ls_stage maps the lobby slot to it. */
KTEXT static u32 inv_extra(u32 n)
{
    unsigned char *H = stg_buf + 8;                         /* +0 types[8], +8 groups[8], +0x10 colours[8] */
    int hum[8], nh = 0;
    for (int k = 0; k < 8; k++) if (H[k] == 1 || H[k] == 2) hum[nh++] = k;
    int np = (int)net_nplayers > 6 ? 6 : (int)net_nplayers;
    if (nh < 2 || np <= nh) return n;
    u32 cnt = *(u32 *)(stg_buf + 584);
    if (cnt > 1000 || 588 + cnt * 548 > n) return n;
    int maxid = 0;
    for (u32 i = 0; i < cnt; i++) { int id = *(i32 *)(stg_buf + 588 + i * 548 + 0x20); if (id > maxid) maxid = id; }
    static unsigned char *nw; int nn = 0;
    if (!nw) nw = G_NEW(16 * 548);
    if (!nw) return n;
    for (int L = nh; L < np; L++) {
        int f = -1;
        for (int k = 1; k < 8; k++) if (H[k] == 0) { f = k; break; }
        if (f < 0) break;
        H[f] = 2; H[8 + f] = H[8 + hum[0]]; inv_st[L] = (signed char)f;
        int e = L - nh, src = hum[nh - 1 - e % nh], rep = e / nh + 1;   /* v100i: extras start next to P3, P2, P1 in turn */
        for (u32 i = 0; i < cnt && nn < 16; i++) {
            unsigned char *t = stg_buf + 588 + i * 548;
            if (t[0x24] != src) continue;
            unsigned char *d = nw + nn * 548;
            for (int q = 0; q < 548; q++) d[q] = t[q];
            d[0x24] = (unsigned char)f; d[0x5a] = 0xFF;
            *(i32 *)(d + 0x20) = maxid + 1 + nn;
            *(float *)(d + 0x48) += 600.0f * (float)rep; *(float *)(d + 0x4c) += 600.0f * (float)rep;
            nn++;
        }
        ls_log("invasion: extra player %d plays stage slot %d", L, f, 0, 0);
    }
    if (!nn || n + nn * 548 >= 0x80000) return n;
    unsigned char *end = stg_buf + 588 + cnt * 548;
    u32 taillen = n - (u32)(end - stg_buf);
    for (u32 q = taillen; q-- > 0;) end[nn * 548 + q] = end[q];
    for (int q = 0; q < nn * 548; q++) end[q] = nw[q];
    *(u32 *)(stg_buf + 584) = cnt + nn;
    return n + nn * 548;
}
/* v100d: each human slot's main (hero) placement first among its placements - IceStorm lists sub_P3 1/2 before P3, so P3's
   hero troop was the player's 2nd troop (USER: Walter moved to his second unit with no control; extra player not on Morene) */
KTEXT static void main_first(u32 n)
{
    unsigned char *H = stg_buf + 8;
    u32 cnt = *(u32 *)(stg_buf + 584);
    if (cnt > 1000 || 588 + cnt * 548 > n) return;
    static unsigned char tmp[548];
    for (int k = 0; k < 8; k++) {
        if (H[k] != 1 && H[k] != 2) continue;
        int first = -1, mn = -1;
        for (u32 i = 0; i < cnt; i++) {
            unsigned char *t = stg_buf + 588 + i * 548;
            if (t[0x24] != k) continue;
            if (first < 0) first = (int)i;
            if (t[0x25]) { mn = (int)i; break; }
        }
        if (first < 0 || mn <= first) continue;
        unsigned char *base = stg_buf + 588;
        for (int q = 0; q < 548; q++) tmp[q] = base[mn * 548 + q];
        for (int i = mn; i > first; i--) for (int q = 0; q < 548; q++) base[i * 548 + q] = base[(i - 1) * 548 + q];
        for (int q = 0; q < 548; q++) base[first * 548 + q] = tmp[q];
        ls_log("stage slot %d: hero placement moved first", k, 0, 0, 0);
    }
}
/* v100q (USER: Invasion is very hard - give players a 4th unit, hero + 3 instead of hero + 2): every human stage slot gets one more
   placement, a copy of its last non-hero placement (new id, moved 150 units) that ls_army fills from the player's 4th army troop. */
int inv_cid0 = -1, inv_cidn __attribute__((section(".ktext_d")));     /* test 34: ids of the 4th-unit placements (inv_more), for the stuck-troop log */
KTEXT static u32 inv_more(u32 n)
{
    unsigned char *H = stg_buf + 8;
    u32 cnt = *(u32 *)(stg_buf + 584);
    if (cnt > 1000 || 588 + cnt * 548 > n) return n;
    int maxid = 0;
    for (u32 i = 0; i < cnt; i++) { int id = *(i32 *)(stg_buf + 588 + i * 548 + 0x20); if (id > maxid) maxid = id; }
    static unsigned char *nw; int nn = 0;
    if (!nw) nw = G_NEW(8 * 548);
    if (!nw) return n;
    for (int k = 0; k < 8 && nn < 8; k++) {
        if (H[k] != 1 && H[k] != 2) continue;
        int last = -1;
        for (u32 i = 0; i < cnt; i++) { unsigned char *t = stg_buf + 588 + i * 548; if (t[0x24] == k && !t[0x25]) last = (int)i; }
        if (last < 0) continue;
        unsigned char *d = nw + nn * 548, *t = stg_buf + 588 + last * 548;
        for (int q = 0; q < 548; q++) d[q] = t[q];
        d[0x5a] = 0xFF;
        *(i32 *)(d + 0x20) = maxid + 1 + nn;
        *(float *)(d + 0x48) += 150.0f;
        nn++;
    }
    if (!nn || n + nn * 548 >= 0x80000) return n;
    unsigned char *end = stg_buf + 588 + cnt * 548;
    u32 taillen = n - (u32)(end - stg_buf);
    for (u32 q = taillen; q-- > 0;) end[nn * 548 + q] = end[q];
    for (int q = 0; q < nn * 548; q++) end[q] = nw[q];
    *(u32 *)(stg_buf + 584) = cnt + nn;
    inv_cid0 = maxid + 1; inv_cidn = nn;
    ls_log("invasion: 4th unit placement for %d stage slots", nn, 0, 0, 0);
    ls_log("   placement ids %d-%d", maxid + 1, maxid + nn, 0, 0);
    return n + nn * 548;
}
/* TEST25 (USER): Invasion variants, chosen in Create Game and sent to every PC with the start packet (want_dmg in Invasion).
   Randomiser: every enemy wave troop of a normal troop kind gets a random kind from inv_pool (custom jobs included again from Test 29), from a
   seed every PC shares (net_seed, new each game); the wave levels stay. Insanity: every enemy troop is level 99 (stage record
   and every wave spawn, 0x54A946), upgraded as far as up_lv allows (Spearmen, Axemen and Heavy Cavalry are never upgraded),
   and computer troops get their job's skills at that level (sk_live_c). Both can be on. Same file + same seed on every PC. */
int inv_var;
int inv_last __attribute__((section(".ktext_d"))), inv_idlim = 200;   /* test 34: see iv_wait / cad_lim (.bss is full) */
unsigned coop_enm;   /* TEST40 (USER: Swipez - enemy officers still die too quickly): stage slots of the co-op enemies (bit per slot) */
/* TEST28 (USER, Test 27 Invasion randomiser: an enemy troop turned into a Lich showed as a troop of Geralds, could not be
   killed, and the game crashed in the model code): our custom jobs (56-60) are only set up for players' armies, not for
   computer troops from the mission file - left out of the randomiser until they are. */
static const unsigned char inv_pool[] = { 0,1,2,3,4,5,6,7,8,9,10,11,18,19,20,21,22,23,24,25,26,27,28,33,56,57,58,59,60,65,66,67,68,69,70,71,72,73,74 };   /* TEST29: custom jobs back (jsold); 64g: + 65-74 (Roguelike Hero's reserve troops) */
/* TEST39 (USER: "a true randomiser should include all units"): the Randomiser's own pool - every troop kind: Human and Dark Legion
   troops, support and siege (Bomber Wing, Mortar, Ballistas, Catapult, Battaloon, Scorpion, Swamp Mammoth, Dirigible, Wyvern,
   Bone Dragon), Ghouls and Exploding Ghouls, the Encablossa (normal, Flyer, Spitter, Infested), the four elementals (one row each -
   the game has three identical rows per elemental, which would make them 3x as likely) and our custom troops. Left out: walls
   (35, 41), the Scout (36) and the Encablossa column (42) - fixed structures / special placements, not troops. inv_pool above stays
   the list for Roguelike Hero's reserve troops (the player's own army). Kinds come from the stage file, so each map loads their models. */
/* TEST52 (Swipez, Randomiser: Sappers stood still when they died): Sapper (10) and PyroTech (11) left out - work troops, not fighters */
/* v1.5.1 test 21 (Swipez / Nokinsu, Randomiser on IceStorm: both PCs crashed at wave 5 - the dump is an enemy SAPPER troop
   (K2SapperTroop / K2SapperUnit, troop type 11) crashing in its animation; IceStorm has no sappers and neither army had one, so it
   was a Randomiser Orc Sapper): Orc Sapper (28) left out too, like Sapper / PyroTech in TEST52 - work troops, not fighters */
/* 64g (USER 2026-12-20 10:00: "are all the new units added to the Randomiser list and map forge?" - they were not: the pools stopped
   at the Ogre 60): + Elf Ranger 65, Sand-Stalkers 66, Heavy Maulers 67, Javelineers 68, Spellswords 69, Sergeant Spearmen 70, Arein
   High Knights 71, Dwarf Battle Tank 72, Dwarven Cannoneers 73, Scorpion Catapult 74 (stg_setjob: soldier character from njobs,
   look 0 -> each job's own look by nj_map when the troop is built, troop type / race from the tables). 61-64 are the E build's
   Encablossa tree copies of 38 / 40 / 55 / 39 - already in as the originals. */
static const unsigned char inv_rpool[] = { 0,1,2,3,4,5,6,7,8,9,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,29,30,31,32,33,34,37,
                                           38,39,40,43,44,45,46,55,56,57,58,59,60,65,66,67,68,69,70,71,72,73,74 };
/* v1.5.1 test 21: an Invasion map's enemy troops that are in no wave line (IceStorm 13, Ruin 30) get a kind from inv_gpool
   (Archer, Longbow, Mortar, Ballista, Catapult, Dark Elf Archer, Scorpion, Encablossa Spitter). CORRECTION (found after Test 21
   was out): in the shipped IceStorm / Ruin these troops have STARTDISABLE (+0x26 = 0) and no script enables them, so they never
   come onto the field - this changes nothing you can see there. It only matters for a Map Forge map that puts enemy troops on
   the field at start without a wave (they get no AI and stand guard). The golems / wraiths that "don't move" were wave troops:
   still open, see ls_stuck (elementals logged from test 21). */
static const unsigned char inv_gpool[] = { 0, 1, 13, 14, 16, 18, 29, 40 };
static int inv_wid[512] __attribute__((section(".ktext_d")));
static int inv_wn __attribute__((section(".ktext_d")));
static short inv_wf[512] __attribute__((section(".ktext_d"))), inv_wt[512] __attribute__((section(".ktext_d")));   /* test 35: each id's waves */
/* v1.5.1 test 35 (USER 2026-12-07: "every single time a wave starts the troops should be randomized ... a fresh roll every wave";
   one level-3 Swamp Mammoth came back in every wave 2-7 of Ruin): the shipped maps bring the SAME troop back in every wave of a
   line like 2-7, so the Randomiser's one kind per troop showed in all of them. With the Randomiser on, every wave troop whose line
   covers more than one wave gets a copy of its record for each later wave (new ids after the highest; copies of the record, so
   start-disabled, AI, level as the line) and each copy gets its own random kind - from the same shared seed on every PC, so every
   kind's model is loaded with the stage. At the battle's first wave action the wave table (asm inv_set, 0xAE9000) is split to
   match: the line keeps its first wave for the original troop and each later wave names that wave's copy (inv_cp_apply). */
#define INV_CPMAX 700
static short inv_cpo[INV_CPMAX] __attribute__((section(".ktext_d"))), inv_cpw[INV_CPMAX] __attribute__((section(".ktext_d")));
static short inv_cpc[INV_CPMAX] __attribute__((section(".ktext_d")));
static int inv_cpn __attribute__((section(".ktext_d")));
int inv_cpdone __attribute__((section(".ktext_d")));   /* asm inv_reset clears it (new battle) */
int inv_tab_n __attribute__((section(".ktext_d")));    /* asm wave table count (was the asm's own inv_n) */
/* troop ids named by the stage script's wave lines (action 185, params 0-9). Layout as in Bersia Map Forge parseStg: troops,
   u32 + 0x54-byte areas, u32 + variables (68 bytes + value), u32 + groups (id, u32 + triggers: 64-byte name, id, u32 + conditions,
   u32 + actions; a call = code, u32 + values; a value = type, then 4 bytes for 0/1/3 or u32 + bytes for 2). Returns 0 if the
   script could not be read to its end (then nothing counts as a guard). */
KTEXT __attribute__((noinline)) static int inv_waveids(u32 n)
{
    u32 cnt = *(u32 *)(stg_buf + 584), p = 588 + cnt * 548, k, m;
    inv_wn = 0;
#define IW_NEED(x) do { if (p > n || (x) > n - p) return 0; } while (0)
#define IW_U32(v) do { IW_NEED(4); v = *(u32 *)(stg_buf + p); p += 4; } while (0)
    IW_U32(k); if (k > 4096) return 0; IW_NEED(k * 0x54); p += k * 0x54;
    u32 nv; IW_U32(nv); if (nv > 4096) return 0;
    for (u32 i = 0; i < nv; i++) {
        IW_NEED(68); p += 68;
        u32 t; IW_U32(t);
        if (t == 2) { IW_U32(m); IW_NEED(m); p += m; } else if (t == 0 || t == 1 || t == 3) { IW_NEED(4); p += 4; }
    }
    u32 ng; IW_U32(ng); if (ng > 4096) return 0;
    for (u32 g = 0; g < ng; g++) {
        IW_NEED(4); p += 4;
        u32 nt; IW_U32(nt); if (nt > 4096) return 0;
        for (u32 q = 0; q < nt; q++) {
            IW_NEED(68); p += 68;
            for (int side = 0; side < 2; side++) {
                u32 nc; IW_U32(nc); if (nc > 4096) return 0;
                for (u32 c = 0; c < nc; c++) {
                    u32 code, np; IW_U32(code); IW_U32(np); if (np > 256) return 0;
                    i32 lv[14]; int wl0 = inv_wn;
                    for (u32 a = 0; a < np; a++) {
                        u32 t; IW_U32(t);
                        if (t == 2) { IW_U32(m); IW_NEED(m); p += m; }
                        else if (t == 0 || t == 1 || t == 3) {
                            IW_NEED(4);
                            if (a < 14) lv[a] = *(i32 *)(stg_buf + p);
                            if (side == 1 && code == 185 && np == 14 && a < 10 && t == 0 && inv_wn < 512 && *(i32 *)(stg_buf + p) >= 0) inv_wid[inv_wn++] = *(i32 *)(stg_buf + p);
                            p += 4;
                        }
                    }
                    if (side == 1 && code == 185 && np == 14) for (int q = wl0; q < inv_wn; q++) { inv_wf[q] = lv[11]; inv_wt[q] = lv[12]; }   /* test 35 */
                }
            }
        }
    }
#undef IW_NEED
#undef IW_U32
    return 1;
}
/* v1.5.1 test 23 (Beedle via USER 2026-12-06, Kendal 14 co-op: "the encablossians just stop coming with 200+ seconds left in
   the survival"). E1115's 13 respawn triggers ("IF CON_STATE_HP_PERCENT(troop, 0, ==) DO delay, ACT_RENEW_TROOP, ACT_SET_AI")
   have no ACT_RESET_TRIGGER, so each Encablossa troop comes back only ONCE (the same in Crusaders' own trigger engine); two
   armies kill the 13 x 2 lives long before the 800 s count ends. Network co-op: every such trigger gets the condition
   CON_VAR(2, 0, ==) (var 2 = the Encablossa flee, set when the count ends) and ACT_RESET_TRIGGER at the end, so the troops keep
   coming back until the count is over. Same file on every PC -> same script. Returns the new file length. */
KTEXT __attribute__((noinline)) static u32 k14_loop(u32 n)
{
    static const i32 cv[8] = { 19, 3, 0, 2, 0, 0, 0, 1 }, rs[2] = { 53, 0 };   /* CON_VAR(2, 0, ==); ACT_RESET_TRIGGER() */
    u32 cnt = *(u32 *)(stg_buf + 584), p = 588 + cnt * 548, k, m, nl = 0;
#define KL_NEED(x) do { if (p > n || (x) > n - p) return n; } while (0)
#define KL_U32(v) do { KL_NEED(4); v = *(u32 *)(stg_buf + p); p += 4; } while (0)
    KL_U32(k); if (k > 4096) return n; KL_NEED(k * 0x54); p += k * 0x54;
    u32 nv; KL_U32(nv); if (nv > 4096) return n;
    for (u32 i = 0; i < nv; i++) {
        KL_NEED(68); p += 68;
        u32 t; KL_U32(t);
        if (t == 2) { KL_U32(m); KL_NEED(m); p += m; } else { KL_NEED(4); p += 4; }
    }
    u32 ng; KL_U32(ng); if (ng > 4096) return n;
    for (u32 g = 0; g < ng; g++) {
        KL_NEED(4); p += 4;
        u32 nt; KL_U32(nt); if (nt > 4096) return n;
        for (u32 q = 0; q < nt; q++) {
            KL_NEED(68); p += 68;
            u32 pc = p, pa = 0, nc0 = 0, c0 = 0; int renew = 0, reset = 0;
            for (int side = 0; side < 2; side++) {
                u32 nc; if (side) pa = p; KL_U32(nc); if (nc > 4096) return n;
                if (!side) nc0 = nc;
                for (u32 c = 0; c < nc; c++) {
                    u32 code, np; KL_U32(code); KL_U32(np); if (np > 256) return n;
                    if (!side && !c) c0 = code;
                    if (side && code == 75) renew = 1;
                    if (side && code == 53) reset = 1;
                    for (u32 a = 0; a < np; a++) {
                        u32 t; KL_U32(t);
                        if (t == 2) { KL_U32(m); KL_NEED(m); p += m; } else { KL_NEED(4); p += 4; }
                    }
                }
            }
            if (nc0 != 1 || c0 != 13 || !renew || reset || n + 40 >= 0x80000) continue;
            /* p = end of this trigger, pa = its action count: add the reset at p, then the condition before pa */
            for (u32 z = n; z-- > p;) stg_buf[z + 8] = stg_buf[z];
            memcpy(stg_buf + p, rs, 8); n += 8;
            for (u32 z = n; z-- > pa;) stg_buf[z + 32] = stg_buf[z];
            memcpy(stg_buf + pa, cv, 32); n += 32;
            *(u32 *)(stg_buf + pc) += 1; *(u32 *)(stg_buf + pa + 32) += 1;
            p += 40; nl++;
        }
    }
#undef KL_NEED
#undef KL_U32
    ls_log("co-op stage: Kendal 14 - %d Encablossa respawn triggers repeat until the count ends", nl, 0, 0, 0);
    return n;
}
/* v1.5.1 test 11 (USER 2026-12-02: "include hero units with enemy AI ... mixed in random like any other troop kind ... all heroes"):
   the Randomiser also gives about 1 in 12 of the foot troops it makes a campaign hero as leader, the way the campaign missions do
   it (e.g. 0060 Rupert / Gerald, 5020 Leinhart / Regnier / Cirith, 5080 Lucretia, 4070 Kendal, 4050 Walter: a computer-owned
   troop with the hero's character as LEADERID, look 0). The game then builds the computer version of that hero (K2Rupert,
   K2Leinhart ... officer classes; Gerald, Regnier, Kendal, Lucretia and Walter keep their hero class), which fights with the
   hero's attacks and specials exactly as in the campaign. Their troop ids go to inv_hid for ih_tick (a knocked-out computer
   hero is taken off the field after 10 s). Same file + same seed on every PC. */
static const unsigned char inv_heroes[] = { 26, 32, 33, 34, 35, 36, 37, 38, 43, 44, 68 };
/* USER 2026-12-16: a computer troop the map puts under Thane (74, Bersia Map Forge "Led by") is a hero troop too (kept, taken off
   10 s after a knock-out) and wears his look 5. The Randomiser's pick list above is unchanged (same picks for the same seed). */
KTEXT __attribute__((noinline)) static int inv_is_hero(int c)
{
    if (c == TH_CH) return 1;
#pragma nounroll
    for (u32 q = 0; q < sizeof inv_heroes; q++) if (c == inv_heroes[q]) return 1;
    return 0;
}
int inv_hid[24] __attribute__((section(".ktext_d")));
int inv_hn __attribute__((section(".ktext_d")));
/* v1.5.1 test 15 (Keaton / USER 2026-12-03: "MP modes clean enemy leaders and officers ... would they even appear?"): every
   network battle's load wipes the leader of each computer troop (CGame::ResetCustomTroopRosterFlags 0x6A2380 -> +0x58 = 0 at
   0x6A2402, asm ldr_keep), which also wiped the Randomiser's heroes above. Keep: co-op (all leaders, as before) and, in
   Invasion, a computer troop led by one of the 11 heroes (from the Randomiser or put in the map with Bersia Map Forge). All
   other computer troops lose their leader as before. Same stage file on every PC -> same answer on every PC. */
KTEXT int ldr_keep_c(unsigned char *t)
{
    if (t[0x58] == TH_CH) t[0x59] = 5;   /* Thane's look (thane.c TH_LOOK) */
    if (coop_net()) return 1;
    if (want_mode == 1 && t[0x25] != 1 && inv_is_hero(t[0x58])) return 1;
    return 0;
}
/* test 15: hero-led computer troops the map itself has (Bersia Map Forge "Led by") join inv_hid, so a knocked-out one is taken
   off the field after 10 s like the Randomiser's (ih_tick, net.c) */
KTEXT static void inv_mapheroes(u32 n)
{
    unsigned char *H = stg_buf + 8;
    u32 cnt = *(u32 *)(stg_buf + 584);
    for (u32 i = 0; i < cnt && 588 + (i + 1) * 548 <= n && inv_hn < 24; i++) {
        unsigned char *t = stg_buf + 588 + i * 548; int o = t[0x24], id = *(i32 *)(t + 0x20), k;
        if (o >= 8 || H[o] < 3 || H[o] > 5 || H[8 + o] == H[8] || t[0x25] == 1) continue;
        if (!inv_is_hero(t[0x58])) continue;
        for (k = 0; k < inv_hn; k++) if (inv_hid[k] == id) break;
        if (k < inv_hn) continue;
        inv_hid[inv_hn++] = id;
        ls_log("invasion: map troop %d led by hero character %d", id, t[0x58], 0, 0);
    }
}
KTEXT __attribute__((noinline)) static u32 inv_split(u32 n)
{
    inv_cpn = 0;
    if (!inv_waveids(n)) return n;
    u32 cnt = *(u32 *)(stg_buf + 584);
    int maxid = 0;
    for (u32 i = 0; i < cnt; i++) { int id = *(i32 *)(stg_buf + 588 + i * 548 + 0x20); if (id > maxid) maxid = id; }
    int add = 0;
    for (int q = 0; q < inv_wn; q++) {
        int f = inv_wf[q], t = inv_wt[q], has = 0;
        if (!(t > f && f >= 0 && t < 1000)) continue;
        for (u32 i = 0; i < cnt && !has; i++) if (*(i32 *)(stg_buf + 588 + i * 548 + 0x20) == inv_wid[q]) has = 1;
        if (has) add += t - f;                            /* a line naming a troop the map lacks gets no copies */
    }
    if (add > INV_CPMAX) add = INV_CPMAX;
    if (!add || maxid + add >= 999 || n + (u32)add * 548 >= 0x80000) { if (add) ls_log("invasion randomiser: no per-wave copies (%d needed, highest id %d)", add, maxid, 0, 0); return n; }
    unsigned char *end = stg_buf + 588 + cnt * 548;
    u32 taillen = n - (u32)(end - stg_buf);
    for (u32 q = taillen; q-- > 0;) end[add * 548 + q] = end[q];
    int k = 0;
    for (int q = 0; q < inv_wn && k < add; q++) {
        int f = inv_wf[q], t = inv_wt[q], id = inv_wid[q];
        if (!(t > f && f >= 0 && t < 1000)) continue;
        unsigned char *src = 0;
        for (u32 i = 0; i < cnt; i++) if (*(i32 *)(stg_buf + 588 + i * 548 + 0x20) == id) { src = stg_buf + 588 + i * 548; break; }
        if (!src) continue;
        for (int w = f + 1; w <= t && k < add; w++) {
            unsigned char *d = end + k * 548;
            for (int b = 0; b < 548; b++) d[b] = src[b];
            *(i32 *)(d + 0x20) = maxid + 1 + k;
            inv_cpo[k] = (short)id; inv_cpw[k] = (short)w; inv_cpc[k] = (short)(maxid + 1 + k);
            k++;
        }
    }
    inv_cpn = k;
    *(u32 *)(stg_buf + 584) = cnt + k;
    ls_log("invasion randomiser: %d per-wave copies of wave troops (ids %d-%d) - a fresh kind every wave", k, maxid + 1, maxid + k, 0);
    return n + (u32)k * 548;
}
/* first wave action of the battle: the wave table lines that cover several waves keep their first wave; each later wave of the
   line names that wave's copy (same AI and level). Same table on every PC (made by the same script actions). */
KTEXT __attribute__((noinline)) void inv_cp_apply(void)
{
    if (inv_cpdone || !inv_cpn || !(inv_var & 1)) return;
    inv_cpdone = 1;
    int n0 = inv_tab_n, added = 0;
    for (int e = 0; e < n0; e++) {
        i32 *E = (i32 *)(0xAE9000 + e * 20);
        int id = E[0], f = E[2], t = E[3];
        if (t <= f) continue;
        int any = 0;
        for (int c = 0; c < inv_cpn; c++) {
            if (inv_cpo[c] != id || inv_cpw[c] <= f || inv_cpw[c] > t || inv_cpc[c] < 0 || inv_tab_n >= 1024) continue;
            i32 *N = (i32 *)(0xAE9000 + inv_tab_n * 20);
            N[0] = inv_cpc[c]; N[1] = E[1]; N[2] = inv_cpw[c]; N[3] = inv_cpw[c]; N[4] = E[4];
            inv_tab_n++; added++; any = 1;
        }
        if (any) E[3] = f;
    }
    ls_log("invasion randomiser: wave table %d -> %d lines (each later wave of a line brings its own copy)", n0, inv_tab_n, added, 0);
}
/* 64g: the wave spawn (0x54A8B5 loop) takes the wave table's troop id k to the battle's troop 0x597270(k) and reads its leader at
   once (0x54A923 -> 0x4235F0) - a wave line naming a troop the map does not have crashed (CrimsonSpark's dump). iv_wnull at 0x54A91D
   (`mov [ebp-0x60],eax; mov ecx,[ebp-0x60]`): no troop -> that line is skipped (the loop's own "not this wave" path 0x54AA12), logged
   once a battle. Every real troop spawns exactly as before. */
__attribute__((section(".ktext_d"))) int iv_wn;
KT2 __attribute__((used, noinline)) void iv_wlog(int k) { if (iv_wn++ < 4) ls_log("invasion: wave line names troop %d, which this map does not have - skipped", k, 0, 0, 0); }
KT2 __attribute__((naked, used)) void iv_wnull(void)
{
    __asm__("movl %eax, -0x60(%ebp)\n\ttestl %eax, %eax\n\tjnz 1f\n\tpushal\n\tpushl -0x54(%ebp)\n\tcall iv_wlog\n\taddl $4, %esp\n\tpopal\n"
            "\tpushl $0x54AA12\n\tret\n1:\n\tmovl %eax, %ecx\n\tpushl $0x54A923\n\tret");
}
KTEXT static int inv_hfoot(int j) { return (j >= 2 && j <= 6) || j == 20 || j == 21 || j == 23 || j == 26 || j == 27; }
KTEXT static int inv_inpool(int j) { for (u32 q = 0; q < sizeof inv_rpool; q++) if (inv_rpool[q] == j) return 1; return 0; }
KTEXT __attribute__((noinline)) static void inv_variant(u32 n)
{
    inv_var = want_mode == 1 ? (want_dmg & 7) : 0;   /* TEST36: 4 = Roguelike */
    if (inv_var >= 4 || !(inv_var & 3) || n < 592) return;   /* TEST36/38: 4, 5 = Roguelike (no randomiser) */
    unsigned char *H = stg_buf + 8;
    u32 cnt = *(u32 *)(stg_buf + 584), r = net_seed ^ 0x9E3779B9u, nr = 0, ni = 0, ng = 0;
    int sok = (inv_var & 1) ? inv_waveids(n) : 0;                          /* test 21: which troops are wave troops */
    if (sok) for (int c = 0; c < inv_cpn && inv_wn < 512; c++) if (inv_cpc[c] >= 0) inv_wid[inv_wn++] = inv_cpc[c];   /* test 35: copies too */
    for (u32 i = 0; i < cnt && 588 + (i + 1) * 548 <= n; i++) {
        unsigned char *t = stg_buf + 588 + i * 548; int o = t[0x24], j = *(short *)(t + 0x1c4);
        if (o >= 8 || H[o] < 3 || H[o] > 5 || H[8 + o] == H[8]) continue;      /* computer players on another team */
        if (!inv_inpool(j)) { if (inv_var & 2) { t[0x5b] = 99; ni++; } continue; }   /* heroes and structures keep their kind */
        int guard = 0;
        if (sok) { int id = *(i32 *)(t + 0x20), w; for (w = 0; w < inv_wn; w++) if (inv_wid[w] == id) break; guard = w == inv_wn; }
        if ((inv_var & 1) && guard) { r = r * 1103515245u + 12345u; j = inv_gpool[(r >> 16) % sizeof inv_gpool]; stg_setjob(t, j); nr++; ng++; }
        else if (inv_var & 1) { r = r * 1103515245u + 12345u; j = inv_rpool[(r >> 16) % sizeof inv_rpool]; stg_setjob(t, j); nr++; }
        if ((inv_var & 1) && inv_hn < 24 && inv_hfoot(j) && t[0x58] == (unsigned char)jsold(j, 0)) {
            r = r * 1103515245u + 12345u;
            if ((r >> 16) % 12 == 0) {
                r = r * 1103515245u + 12345u;
                t[0x58] = inv_heroes[(r >> 16) % sizeof inv_heroes]; t[0x59] = 0;
                inv_hid[inv_hn++] = *(i32 *)(t + 0x20);
                ls_log("invasion randomiser: troop %d (job %d) led by hero character %d", *(i32 *)(t + 0x20), j, t[0x58], 0);
            }
        }
        if (inv_var & 2) { int u = up_lv(j, 99); if (u != j) stg_setjob(t, u); t[0x5b] = 99; ni++; }
    }
    ls_log("invasion variant %d: %d troops randomised, %d at level 99, %d hero leaders", inv_var, (int)nr, (int)ni, inv_hn);
    if (inv_var & 1) ls_log("invasion randomiser: %d wave troop ids in the script (read %d), %d base guards given a guard kind", inv_wn, sok, (int)ng, 0);
}
/* test 37 (USER: a map's human slots need not be 1..n - a mission with computer sides in slots 4-5 and players in 6-8):
   Versus and Missions put the lobby players into the map's human slots in order (ls_stage). Maps whose human slots are 1..n are
   unchanged (no entry). Invasion keeps its own way (inv_extra). */
KTEXT static void hum_map(void)
{
    unsigned char *H = stg_buf + 8;
    int L = 0;
    for (int k = 0; k < 8 && L < 6; k++) if (H[k] == 1 || H[k] == 2) { if (k != L) inv_st[L] = (signed char)k; L++; }
}
KTEXT static void *stg_colours(const char *path, const char *mode)
{
    void *f = C_FOPEN(path, mode);
    if (!f) return f;
    if (!stg_buf) stg_buf = G_NEW(0x80000);
    if (!stg_buf) return f;
    u32 n = 0, r;
    while (n < 0x80000 && (r = C_FREAD(stg_buf + n, 1, 0x80000 - n, f)) > 0) n += r;
    C_FCLOSE(f);
    f = C_FOPEN(path, mode);
    if (n < 592 || n >= 0x80000 || *(i32 *)stg_buf != 0x3E9) return f;
    { u32 h = 2166136261u; for (u32 q = 0; q < n; q++) { h ^= stg_buf[q]; h *= 16777619u; } coop_stg_crc = h; }   /* v99: stage fingerprint */
    for (int k = 0; k < 6; k++) inv_st[k] = -1;
    main_first(n);                                          /* v100d */
    if (want_mode == 0 || want_mode == 3) hum_map();        /* test 37 */
    if (want_mode == 1) n = inv_extra(n);                   /* v100: Ruin 3 / IceStorm 4 players */
    if (want_mode == 1) n = inv_more(n);                    /* v100q: hero + 3 units */
    if (want_mode == 1) inv_idlim = 1000;                   /* test 34: wave-beaten check counts troop ids up to 999 */
    inv_var = 0;                                            /* TEST36: no variant left over from an earlier Invasion game */
    inv_hn = 0;                                             /* test 11: no computer heroes left over */
    coop_enm = 0;                                           /* TEST40: co-op enemy slots (leader HP +50%), set below in co-op */
    inv_cpn = 0;
    if (want_mode == 1 && (want_dmg & 7) < 4 && (want_dmg & 1)) n = inv_split(n);   /* test 35: Randomiser - a fresh kind every wave */
    if (want_mode == 1) inv_variant(n);                     /* TEST25: Randomiser / Insanity */
    if (want_mode == 1) inv_mapheroes(n);                   /* test 15: the map's own hero-led troops */
    /* v100n (USER dump, extra player put into watching at the start): the loader set the local player index G+0x704 from
       ls_load_slot BEFORE this stage file was read, i.e. before inv_st existed -> an extra player became stage slot 3 = the
       Invasion ENEMY player; the map's 'player 3 loses' then ended the extra player's battle. Set it again now. */
    { int ls = ls_load_slot(); if (ls > 0) *(i32 *)(0xA75198 + 0x704) = ls; }
    ls_hdr_colours(stg_buf + 4);
    void *g = temp_open(path, mode, stg_buf, n);
    if (!g) return f;
    C_FCLOSE(f);
    return g;
}
/* v100p multiplayer balance (USER), active only while a network battle is loaded (Versus, co-op, multiplayer Invasion) and for
   every troop in it, AI included. Set at each .stg open before the stage builds its troops, put back for any other stage and
   when the network battle ends. Same on every PC (the fingerprint hashes these arrays).
   TroopInfo in memory [G+0x5a0]: to[0] rows 0x60 (file int 11 = ranged attack -> float +0x2c; file ints 14-23 = damage taken
   x100 -> floats /100: +0x38 melee, +0x3c ranged, +0x44 FRONTAL (file 16), +0x40 explosion (file 17), ...), to[1] rows 0x14
   (+4 = soldier HP float, file int 25).
   - Longbow (row 1): ranged attack 26 -> 23 (~-10%; Archer 20). USER: "longbows slightly overtuned".
   - Thunder Rhino elementals (rows 45, 49, 53): soldier HP 5000 -> 6000 (+20%), frontal 2.5 (-150 resistance) -> 1.0 (neutral).
     USER: "far too weak in PvP". */
struct mpb { short tab, row, off; float from, to; };
static const struct mpb mpb_tab[] = {
    { 0,  1, 0x2c,   26.0f,   20.0f },   /* TEST18: Longbow 23 -> 20 (USER 2026-11-14 option 1, archers too strong in MP) */
    { 0,  0, 0x2c,    0.0f,   0.85f },   /* TEST18: Archer x0.85 (20 -> 17) - from 0 = multiply */
    { 0, 18, 0x2c,    0.0f,   0.85f },   /* TEST18: Dark Archer x0.85 */
    { 0, 19, 0x2c,    0.0f,   0.85f },   /* TEST18: Cavalry Archer x0.85 */
    { 1, 45, 0x04, 5000.0f, 6000.0f }, { 0, 45, 0x44, 2.5f, 1.0f },
    { 1, 49, 0x04, 5000.0f, 6000.0f }, { 0, 49, 0x44, 2.5f, 1.0f },
    { 1, 53, 0x04, 5000.0f, 6000.0f }, { 0, 53, 0x44, 2.5f, 1.0f },
};
#define MPB_N (int)(sizeof(mpb_tab) / sizeof(mpb_tab[0]))
static float mpb_orig[MPB_N]; static unsigned char mpb_set[MPB_N];
void lb_trim(int on)
{
    char **to = *(char ***)(0xA75198 + 0x5a0);
    if (!to || !to[0] || !to[1]) return;
    u32 n = ((u32 *)to)[3];
    for (int i = 0; i < MPB_N; i++) {
        const struct mpb *m = &mpb_tab[i];
        if ((u32)m->row >= n) continue;
        float *f = (float *)(to[m->tab] + m->row * (m->tab ? 0x14 : 0x60) + m->off);
        if (on && !mpb_set[i]) { mpb_orig[i] = *f; if (m->from == 0.0f) *f = *f * m->to; else if (*f == m->from) *f = m->to; mpb_set[i] = 1; }
        else if (!on && mpb_set[i]) { *f = mpb_orig[i]; mpb_set[i] = 0; }
    }
}
/* ---- v1.2 (USER: "generate a flat map for invasion ... same amount of slots ... plain grass"): Invasion map id 26 "Plains".
   Built at run time from the installed 9_IceStorm files into Data\Mission\Live\9_Plains.{map,dds,stg}, so no extra files ship:
   - .map: same 200x200 size, grass tileset (area02, base tiles 0-3 with random flips), one flat height, no trees (IceStorm's
     802 trees removed, its healing tombstone kept), all cells open (the game itself blocks 3000 units at each edge),
     no forest cover, no fire fuel.
   - .dds: plain grass minimap (512x512 DXT1), the blocked edge darker.
   - .stg: IceStorm's stage file (same 6 player slots, waves, enemy AI AI2_Ruin.txt, spawns) with MAPNAME / MINIMAPNAME
     pointing at the new files. Every PC builds the same bytes. ---- */
#define PL_DIR "Data\\Mission\\Live\\"
#define PL_H 300
static int pl_done;
static u32 pl_rng;
KTEXT static u32 pl_rand(void) { pl_rng = pl_rng * 1103515245u + 12345u; return pl_rng >> 16; }
KTEXT static void *pl_read(const char *path, u32 max, u32 *len)
{
    *len = 0;
    void *f = C_FOPEN(path, "rb");
    if (!f) return 0;
    unsigned char *b = G_NEW(max);
    if (b) { u32 r; while (*len < max && (r = C_FREAD(b + *len, 1, max - *len, f)) > 0) *len += r; }
    C_FCLOSE(f);
    return b;
}
KTEXT static int pl_write(const char *path, const void *buf, u32 len)
{
    void *k32 = (*(fn_gmh2 *)0x988170)("kernel32.dll");
    if (!k32) return 0;
    fn_wf wf = (fn_wf)(*(fn_gpa2 *)0x98829C)(k32, "WriteFile");
    if (!wf) return 0;
    void *h = (*(fn_cf *)0x988134)(path, 0x40000000, 0, 0, 2, 0x80, 0);
    if (h == (void *)-1) return 0;
    u32 w = 0; int ok = wf(h, buf, len, &w, 0) && w == len;
    (*(fn_ch *)0x988144)(h);
    return ok;
}
KTEXT static void pl_name(unsigned char *d, const char *s, int room)
{
    int i = 0;
    for (; s[i] && i < room - 1; i++) d[i] = (unsigned char)s[i];
    for (; i < room; i++) d[i] = 0;
}
KTEXT void plains_make(void)
{
    if (pl_done) return;
    pl_done = 1;
    const int W = 200, H = 200;
    u32 n = 0;
    unsigned char *src = pl_read(PL_DIR "9_IceStorm.map", 0x40000, &n);
    if (!src || n < 64 || *(u32 *)src != 0x6d) { ls_log("plains: 9_IceStorm.map not readable (%d)", (int)n, 0, 0, 0); return; }
    /* IceStorm's healing tombstone (prop 420) */
    unsigned char heal[24]; int has_heal = 0;
    {
        u32 nc = *(u32 *)(src + 4), c1 = 0;
        for (u32 k = 0; k < nc && k < 16; k++) if (*(u32 *)(src + 8 + k * 8) == 1) c1 = *(u32 *)(src + 12 + k * 8);
        if (c1 && c1 + 4 <= n) {
            u32 pc = *(u32 *)(src + c1);
            for (u32 i = 0; i < pc && c1 + 28 + i * 24 <= n; i++) {
                unsigned char *r = src + c1 + 4 + i * 24;
                if (*(i32 *)r == 420) { for (int q = 0; q < 24; q++) heal[q] = r[q]; *(float *)(heal + 12) = (float)PL_H; has_heal = 1; break; }
            }
        }
    }
    u32 sz0 = 264 + 2 * W * H + 2 * (W + 1) * (H + 1), sz1 = 4 + 24 * has_heal, sz2 = 8 + W * H, sz3 = 8 + 64 * 64, sz5 = sz3;
    u32 hdr = 8 + 5 * 8 + 8 + 4 * has_heal;
    u32 tot = hdr + sz0 + sz1 + sz2 + sz3 + sz5;
    unsigned char *m = G_NEW(tot);
    if (!m) return;
    for (u32 q = 0; q < tot; q++) m[q] = 0;
    u32 o0 = hdr, o1 = o0 + sz0, o2 = o1 + sz1, o3 = o2 + sz2, o5 = o3 + sz3;
    u32 *h32 = (u32 *)m;
    h32[0] = 0x6d; h32[1] = 5;
    h32[2] = 0; h32[3] = o0; h32[4] = 1; h32[5] = o1; h32[6] = 2; h32[7] = o2; h32[8] = 3; h32[9] = o3; h32[10] = 5; h32[11] = o5;
    m[48] = 'P'; m[49] = 'I'; m[50] = 'N'; m[51] = 'F'; *(u32 *)(m + 52) = (u32)has_heal;
    if (has_heal) *(i32 *)(m + 56) = 420;
    pl_name(m + o0, "area02_maptile.tga", 256);
    *(u32 *)(m + o0 + 256) = W; *(u32 *)(m + o0 + 260) = H;
    unsigned short *tl = (unsigned short *)(m + o0 + 264);
    pl_rng = 0x9A1215u;
    for (int i = 0; i < W * H; i++) {
        u32 r = pl_rand(), f = pl_rand() % 100;
        u32 fl = f < 60 ? 0 : f < 74 ? 1 : f < 88 ? 2 : 3;        /* flip mix of the grass Versus maps (Halmoral) */
        tl[i] = (unsigned short)((r & 3) | (fl << 14));
    }
    short *hg = (short *)(m + o0 + 264 + 2 * W * H);
    for (int i = 0; i < (W + 1) * (H + 1); i++) hg[i] = PL_H;
    *(u32 *)(m + o1) = (u32)has_heal;
    if (has_heal) for (int q = 0; q < 24; q++) m[o1 + 4 + q] = heal[q];
    *(u32 *)(m + o2) = W; *(u32 *)(m + o2 + 4) = H;                 /* cell attributes: all open */
    *(u32 *)(m + o3) = 64; *(u32 *)(m + o3 + 4) = 64;
    for (int i = 0; i < 4096; i++) m[o3 + 8 + i] = 255;            /* openness (unused by the game) */
    *(u32 *)(m + o5) = 64; *(u32 *)(m + o5 + 4) = 64;               /* fire fuel: none */
    int okm = pl_write(PL_DIR "9_Plains.map", m, tot);
    /* minimap: 512x512 DXT1 */
    u32 dl = 128 + 128 * 128 * 8;
    unsigned char *dd = G_NEW(dl);
    int okd = 0;
    if (dd) {
        for (u32 q = 0; q < 128; q++) dd[q] = 0;
        u32 *D = (u32 *)dd;
        D[0] = 0x20534444; D[1] = 124; D[2] = 0x81007; D[3] = 512; D[4] = 512; D[5] = 512 * 512 / 2;
        D[19] = 32; D[20] = 4; D[21] = 0x31545844; D[27] = 0x1000;
        int edge = 3000 * 512 / 25000 / 4;                          /* blocked border in 4x4 blocks */
        for (int by = 0; by < 128; by++) for (int bx = 0; bx < 128; bx++) {
            unsigned char *b = dd + 128 + (by * 128 + bx) * 8;
            int e = bx < edge || by < edge || bx >= 128 - edge || by >= 128 - edge;
            unsigned short c0 = e ? (unsigned short)((34 >> 3) << 11 | (58 >> 2) << 5 | (24 >> 3)) : (unsigned short)((98 >> 3) << 11 | (138 >> 2) << 5 | (58 >> 3));
            unsigned short c1 = e ? (unsigned short)((26 >> 3) << 11 | (44 >> 2) << 5 | (18 >> 3)) : (unsigned short)((78 >> 3) << 11 | (114 >> 2) << 5 | (44 >> 3));
            *(unsigned short *)b = c0; *(unsigned short *)(b + 2) = c1;
            *(u32 *)(b + 4) = (pl_rand() << 16 | pl_rand()) & 0x55555555u;   /* speckle between the two greens */
        }
        okd = pl_write(PL_DIR "9_Plains.dds", dd, dl);
    }
    /* stage file */
    u32 sl = 0; int oks = 0;
    unsigned char *st = pl_read(PL_DIR "9_IceStorm.stg", 0x80000, &sl);
    if (st && sl > 0x80 && *(i32 *)st == 0x3E9) {
        pl_name(st + 0x20, "9_Plains.map", 15);                   /* "9_IceStorm.map\0" */
        pl_name(st + 0x60, "9_Plains.bmp", 15);
        oks = pl_write(PL_DIR "9_Plains.stg", st, sl);
    }
    ls_log("plains: map %d (%d bytes) minimap %d stage %d", okm, (int)tot, okd, oks);
}
void afw_reset(void);
#ifdef KUF_ENCA
/* USER 2026-11-23 (E.Regnier: "his fire ability is still orange"): particle slot 123 (never used by the game) gets its own copy
   of slot 6 KUF2_PTL_REG_FIRE (data\Particle\Reg_Fire.spf, loaded the normal way through 0x87D160) with each member's start /
   end colour turned blue (red and blue swapped: orange 0.8,0.14,0 -> 0,0.14,0.8; the flame core 1,0.8,0.23 -> 0.23,0.8,1).
   Its textures are grey (L8), so the colour comes only from these values. Regnier's two REG_FIRE emitters (0x643FFC fire
   sword, 0x846D0A K2RegnierView) use slot 123 in the E build; Flame Wraiths keep slot 6. */
static int rn_blue_done;
void rn_blue(void);
/* USER 2026-11-23 (E.Regnier must be his own hero, normal Regnier unchanged; agreed: a hero-list entry using Regnier's body):
   E.Regnier = unit type 34 whose troop is an Encablossa troop (job 61, set by enca_build). Everything E-specific keys on that. */
KTEXT __attribute__((noinline)) int rn_is_e(char *u)
{
    if (!u || *(i32 *)(u + 0x14) != 34) return 0;
    char *t = *(char **)(u + 0x30);
    return t && *(i32 *)(t + 0x1890) == 61;
}
/* army record of E.Regnier (job 61, leader 34): name "E.Regnier" - 0x6B4C80 copies CharInfo's name into the record at every
   battle load (0x6B1E10), hooked at 0x6B4F53 */
KTEXT const char *rn_recname(char *rec, int ch)
{
    if (rec && ch == 34) { static int n __attribute__((section(".data"))); if (n++ < 6) ls_log("E.Regnier check: army record of Regnier, job %d, look %d", *(i32 *)(rec + 0x48), *(i32 *)(rec + 0x30), 0, 0); }
    if (rec && ch == 34 && *(i32 *)(rec + 0x48) == 61) { *(i32 *)(rec + 0x30) = 1; rn_variant(); return "E.Regnier"; }
    if (rec && ch == TH_CH) { *(i32 *)(rec + 0x30) = 5; ea_variants(); }   /* Thane (thane.c): his look 5 at every battle load */
    return ((const char *(TC *)(void *, int))0x6AAE40)((void *)0xA75198, ch);
}
/* his look: kernel special light 40 (table 0xA861B8 has 60 records; the game uses 0-19) = black, blended 45 % into the scene
   light for his model only (object message 0x1F7, applied before each draw by 0x898260) - 55 % brightness, same colours.
   Re-sent from his sword-flame update (0x846D12), so a hit flash (which resets the light) only lasts until the next one. */
KTEXT __attribute__((noinline)) static void rn_e_light(char *view)
{
    char *mdl = *(char **)(view + 8); void *k = *(void **)0xA75BC4;
    if (!mdl || !k) return;
    float *L = (float *)(0xA861B8 + 40 * 0x68);
    for (int i = 0; i < 26; i++) L[i] = 0;
    *(i32 *)L = 3; L[17] = -1.0f;                                  /* directional, straight down; no colour */
    static float w = 0.45f;
    ((void (TC *)(void *, int, int, int, int, float *))0x87FEB0)(k, *(i32 *)(mdl + 0x54), 0x1F7, 40, -1, &w);
}
/* K2RegnierView sword flame (0x846D12 call 0x87A470(slot 6 REG_FIRE ...)): E.Regnier's uses slot 123 (blue copy) */
KTEXT int rn_fire(char *view, int slot)
{
    {   /* USER 2026-11-25 (E.Regnier: no blue fire, solo log had no "blue fire" line): log which Regnier the flame is for */
        static int n __attribute__((section(".data"))); char *u = view ? *(char **)(view + 0x10) : 0, *t = u ? *(char **)(u + 0x30) : 0;
        if (u && n < 6) { n++; ls_log("E.Regnier check: sword flame for unit type %d, troop job %d -> %s", *(i32 *)(u + 0x14), t ? *(i32 *)(t + 0x1890) : -1,
                                      (int)(rn_is_e(u) ? "E.Regnier (blue)" : "normal Regnier"), 0); }
    }
    if (!view || !rn_is_e(*(char **)(view + 0x10))) return slot;
    rn_blue();
    if (!rn_blue_done) { static int m __attribute__((section(".data"))); if (m++ < 3) ls_log("E.Regnier: blue fire not ready (particle slot 6 not loaded yet)", 0, 0, 0, 0); }
    return *(void **)(*(char **)0xA75BC4 + 0x44D8 + 123 * 4) ? 123 : slot;
}
/* USER 2026-11-25 (E.Regnier "still orange flames", solo log had no sword-flame line at all - 0x846D12 only runs while view+0x7c is
   set): his burning sword is KUF2FX_FireSword (made by K2RegnierView's ctor, handle at view+0x60), whose 0x643F40 starts the
   REG_FIRE (6) emitters. The ctor (0x845B10, rn_fsw) records which view owns each FireSword object; 0x643FFC (rn_fsp) asks here
   and E.Regnier's gets the blue copy (123). The attack flame in K2RegnierView::vfunction3 (0x846175, rn_fw2) goes to rn_fire too. */
static char *rn_sw_obj[16] __attribute__((section(".data"))), *rn_sw_view[16] __attribute__((section(".data")));
static int rn_sw_next __attribute__((section(".data")));
KTEXT void rn_sword(char *view, int h)
{
    char *mgr = *(char **)0xA75100;
    if (!mgr || h < 0) return;
    char **pp = ((char **(TC *)(void *, int))0x5E4050)(mgr + 0x2c, h);
    char *o = pp ? *pp : 0;
    if (!o) return;
    int i = 0;
    while (i < 16 && rn_sw_obj[i] != o) i++;
    if (i == 16) { i = rn_sw_next; rn_sw_next = (rn_sw_next + 1) & 15; }
    rn_sw_obj[i] = o; rn_sw_view[i] = view;
}
KTEXT int rn_swslot(char *o)
{
    for (int i = 0; i < 16; i++)
        if (o && rn_sw_obj[i] == o) { char *v = rn_sw_view[i]; return v && *(u32 *)v == 0x9A685C ? rn_fire(v, 6) : 6; }   /* still a K2RegnierView */
    return 6;
}
/* USER 2026-11-23 (E.Regnier his own hero, normal Regnier unchanged; "duplicate Regnier's files and edit them"): E.Regnier is
   Regnier with look 1 - a second mesh variant of Regnier's body type (K2UnitType row 17, job 32 C_REGNIER), "C_DP_RNE.SMF" in
   mesh slot RN_E_MESH. Nothing is shipped: that mesh is read from the player's own C_DP_RN.SMFX (rn_mesh_name) and its body
   texture renamed to C_DP_RNE_Body (rn_mesh_fix); tc_name reads C_DP_RN_Body for it and darkens it (rn_dark). His Body /
   Portrait pictures ask for UV_DU_HERO_REGNIER_1_* (the look is in the file name) -> Regnier's _0_ pictures, darkened. The
   army record's leader look (+0x30, copied to the stage troop +0x59 by 0x6B45A0) is 1. Look 0 (normal Regnier) is untouched. */
#define RN_E_MESH 1095
KTEXT __attribute__((noinline)) void rn_variant(void)
{
    void *mgr = ((void *(*)(void))0x6A4820)();
    if (!mgr) return;
    char *bt = ((char *(TC *)(void *, int))0x6C30D0)(mgr, 32);
    if (!bt) return;
    char **v = (char **)(bt + 0x8c);
    if (!v[0] || v[1] - v[0] != 0x44 || !pfx_i(v[0] + 4, "c_dp_rn.")) return;   /* already done (2 variants), not loaded, not his */
    char *n = ((char *(*)(unsigned))0x8D5E88)(2 * 0x44);     /* the game's operator new: the vector may free it */
    if (!n) return;
    for (int i = 0; i < 0x44; i++) { n[i] = v[0][i]; n[0x44 + i] = 0; }
    *(i32 *)(n + 0x44) = RN_E_MESH;
    { const char *m = "C_DP_RNE.SMF"; for (int i = 0; m[i]; i++) n[0x48 + i] = m[i]; }
    v[0] = n; v[1] = n + 0x88; v[2] = n + 0x88;              /* the old buffer is left alone (never freed) */
    ls_log("E.Regnier: mesh variant 1 added to Regnier's body type (mesh %d, look 0 = mesh %d)", RN_E_MESH, *(i32 *)n, 0, 0);
}
static int rn_mesh_pend;
KTEXT int rn_mesh_name(char *nm)       /* 0x87CEC9: mesh file name [ebp-0x218] ("...C_DP_RNE.SMFX") -> C_DP_RN.SMFX, sync read */
{
    rn_mesh_pend = 0;
    if (!nm) return 0;
    char *b = (char *)base_name(nm);
    if (!pfx_i(b, "c_dp_rne.smf")) return 0;
    for (char *p = b + 7; (p[0] = p[1]) != 0; p++) continue;
    rn_mesh_pend = 1;
    return 1;
}
KTEXT void rn_mesh_fix(unsigned char *buf, int size)   /* after the whole-file read of that mesh: C_DP_RN_Body.* -> C_DP_RNE_Body.* */
{
    if (!rn_mesh_pend) return;
    rn_mesh_pend = 0;
    int c = 0;
    for (int i = 0; buf && i + 13 < size; i++) {
        if (!pfx_i((const char *)buf + i, "c_dp_rn_body.")) continue;
        int e = i; while (e < size && buf[e]) e++;
        if (e + 1 >= size || buf[e + 1] || e - i > 200) continue;   /* room for one more character in the name field */
        for (int j = e; j > i + 7; j--) buf[j] = buf[j - 1];
        buf[i + 7] = 'E'; c++;
    }
    ls_log("E.Regnier: his mesh read from C_DP_RN.SMFX, %d texture names renamed", c, 0, 0, 0);
}
KTEXT __attribute__((noinline)) void rn_blue(void)
{
    char *k = *(char **)0xA75BC4;
    if (!k || rn_blue_done) return;
    char *g6 = *(char **)(k + 0x44D8 + 6 * 4), *g = *(char **)(k + 0x44D8 + 123 * 4);
    if (!g6) return;
    if (!g) { char nm[40]; int i = 0; for (; i < 32 && g6[4 + i]; i++) nm[i] = g6[4 + i]; nm[i] = 0;
              /* USER 2026-11-25 (still orange; log: "blue fire not ready" every time): the name is relative ("reg_fire.spf") - the
                 game reads particle files with the current folder at data\particle (script player 0x5FFDA4..0x5FFF34 does the same) */
              typedef void (TC *fn_cd)(void *, const char *);
              ((fn_cd)0x880700)(k, "data"); ((fn_cd)0x880700)(k, "particle");
              int r = ((int (TC *)(void *, int, const char *))0x87D160)(k, 123, nm);
              ((fn_cd)0x880700)(k, ".."); ((fn_cd)0x880700)(k, "..");
              g = *(char **)(k + 0x44D8 + 123 * 4);
              { static int q __attribute__((section(".data"))); if (q++ < 3) ls_log("E.Regnier: loading blue fire copy of %s -> %d (%s)", (int)nm, r, (int)(g ? "ok" : "failed"), 0); } }
    if (!g) return;
    int n = *(i32 *)(g + 0x24); char *m = *(char **)(g + 0x30);
    if (n <= 0 || n > 8 || !m) return;                     /* not loaded yet (background loader) - next time */
    for (int i = 0; i < n; i++) {
        float *c = (float *)(m + i * 0x94 + 0x54), t;
        t = c[0]; c[0] = c[2]; c[2] = t; t = c[4]; c[4] = c[6]; c[6] = t;
    }
    rn_blue_done = 1;
    ls_log("E.Regnier: blue fire in particle slot 123 (%d members)", n, 0, 0, 0);
}
#endif
/* v1.5.1 test 36 (USER 2026-12-07, Nokinsu: story maps with triggers for online play): a map's own story lines. Map Forge
   saves them after the end of the stage data (the stage loader 0x51A6C0 reads its sections in order and never looks further):
   lines (NUL-terminated), u32 count, u32 bytes of the lines, "BFBT". Read here at every .stg open, on every PC (the file is the
   same everywhere: the custom-map check covers the whole .stg). Text id 60000 + k shows line k: TextTable_GetTextWrapper
   0x808AA0 (used by Act_CharSay's message box, K2MenuOnlyText, Act_ShowTextXY/XY2, the message window) -> tx_get. The line has
   no voice cue, so the game shows it for its unvoiced time, max(60, length * 12 / 5) ticks. */
#define TX_CAP 0xA000
static char *tx_buf __attribute__((section(".ktext_d")));
int tx_n __attribute__((section(".ktext_d")));
static u32 tx_off[256] __attribute__((section(".ktext_d")));
KTEXT __attribute__((noinline)) static void tx_load(const char *path)
{
    tx_n = 0;
    if (!tx_buf) tx_buf = (char *)G_NEW(TX_CAP);
    if (!tx_buf) return;
    void *f = C_FOPEN(path, "rb");
    if (!f) return;
    u32 have = 0, r;
    for (;;) {
        if (have > TX_CAP - 4096) { u32 keep = TX_CAP - 8192; for (u32 i = 0; i < keep; i++) tx_buf[i] = tx_buf[have - keep + i]; have = keep; }
        r = C_FREAD(tx_buf + have, 1, 4096, f);
        if (!r) break;
        have += r;
    }
    C_FCLOSE(f);
    if (have >= 8 && tx_buf[have - 4] == 'B' && tx_buf[have - 3] == 'F' && tx_buf[have - 2] == 'B' && tx_buf[have - 1] == 'M') have -= 8;   /* test 37: mission mark after the lines */
    if (have < 12 || tx_buf[have - 4] != 'B' || tx_buf[have - 3] != 'F' || tx_buf[have - 2] != 'B' || tx_buf[have - 1] != 'T') return;
    u32 cnt = *(u32 *)(tx_buf + have - 12), len = *(u32 *)(tx_buf + have - 8);
    if (!cnt || cnt > 256 || len + 12 > have) return;
    u32 o = have - 12 - len, e = have - 12; int n = 0;
    while (n < (int)cnt && o < e) { tx_off[n++] = o; while (o < e && tx_buf[o]) o++; tx_buf[o < e ? o : e - 1] = 0; o++; }
    tx_n = n;
    ls_log("story lines: %d from the stage file", n, 0, 0, 0);
}
KTEXT void tx_copy(int k, char *out, char *cue)
{
    const char *t = tx_buf + tx_off[k];
    int i = 0;
    if (out) { for (; t[i] && i < 300; i++) out[i] = t[i]; out[i] = 0; }
    if (cue) cue[0] = 0;
}
void rw_copy(char *out);
KTEXT __attribute__((naked)) void tx_get(void)   /* entry of 0x808AA0 (thiscall, 4 args: id, size, out, cue; ret 0x10) */
{
    __asm__("cmpl $59998, 4(%esp)\n\tjne 3f\n\tpushal\n\tpushl 48(%esp)\n\tpushl 48(%esp)\n\tcall th_name\n\taddl $8, %esp\n\tpopal\n"   /* Thane's name (thane.c TH_TXT) */
            "\tmovl $1, %eax\n\tret $16\n3:\n"
            "\tcmpl $59999, 4(%esp)\n\tjne 2f\n\tpushal\n\tpushl 44(%esp)\n\tcall rw_copy\n\taddl $4, %esp\n\tpopal\n"   /* TEST48: reward line (net.c) */
            "\tmovl $1, %eax\n\tret $16\n2:\n"
            "\tmovl 4(%esp), %eax\n\tsubl $60000, %eax\n\tcmpl tx_n, %eax\n\tjae 1f\n"
            "\tpushal\n\tpushl 48(%esp)\n\tpushl 48(%esp)\n\tpushl %eax\n\tcall tx_copy\n\taddl $12, %esp\n\tpopal\n"
            "\tmovl $1, %eax\n\tret $16\n"
            "1:\n\tpushl %ebp\n\tmovl %esp, %ebp\n\tsubl $8, %esp\n\tmovl $0x808AA6, %eax\n\tjmp *%eax");
}
/* TEST41: see the call in stg_fopen - put the Crusaders placements the old baked pass changed into another kind back */
KTEXT __attribute__((noinline)) int crus_restore(unsigned char *buf, int map, u32 cnt)
{
    int done = 0;
    for (u32 q = 0; q < sizeof(crus_fix) / sizeof(crus_fix[0]); q++) {
        if (!ieq(coopf[map - 100], crus_fix[q].m) || crus_fix[q].i >= cnt) continue;
        unsigned char *t = buf + 588 + crus_fix[q].i * 548;
        if (t[0x24] != 0 || *(short *)(t + 0x1c4) != crus_fix[q].bj) continue;
        t[0x58] = crus_fix[q].b58;
        for (int k = 0; k < 24; k++) t[0x80 + k] = crus_fix[q].sk[k];
        for (int k = 0; k < 12; k++) t[0x194 + k] = crus_fix[q].f194[k];
        for (int k = 0; k < 8; k++) t[0x1c4 + k] = crus_fix[q].f1c4[k];
        done++; ls_log("co-op: Crusaders placement %d back to job %d (was %d)", (int)crus_fix[q].i, crus_fix[q].oj, crus_fix[q].bj, 0);
    }
    return done;
}
KTEXT void *stg_fopen(const char *path, const char *mode)
{
    { extern int fly_n, fls_n; fly_n = 0; fls_n = 0; }
#ifdef KUF_ENCA
    rn_blue(); rn_variant();
#endif
    u32 map = *(u32 *)0xAE1808;
    int net = coop_net();
    if (path && map == 26) plains_make();                  /* v1.2: make sure the flat map exists before its stage loads */
    /* 64g (USER 2026-12-20, CrimsonSpark's crash at wave 6 of a solo Spiral after a 4-player IceStorm Invasion, dump 23:09:
       0x4235FA - the wave spawn 0x54A923 read the leader of a troop the map does not have): the Randomiser's per-wave copies (inv_cpn /
       inv_cpo / inv_cpw / inv_cpc), the variant (inv_var) and the computer heroes (inv_hn) were only reset in stg_colours - network
       battles. A battle played alone kept the last network game's, so its first wave action added IceStorm's 188 copy lines
       (troop ids 197-445) to Spiral's wave table, and the first wave naming one had no such troop. Now every stage open starts
       clean; stg_colours sets them again for a network Invasion. */
    if (path && strlen_(path) > 4 && ieq(path + strlen_(path) - 4, ".stg")) { lb_trim(ls_is_net()); afw_reset(); inv_idlim = 200; inv_cid0 = -1; tx_load(path); inv_cpn = 0; inv_var = 0; inv_hn = 0; iv_wn = 0; }   /* test 34; test 36 story lines; 64g: no Invasion state left over */
    if (path && ls_is_net() && strlen_(path) > 4 && ieq(path + strlen_(path) - 4, ".stg")) ls_seed();   /* v100c: same RNG state on every PC before the stage builds its troops */
    if (path && !net && map < 100 && ls_is_net()) return stg_colours(path, mode);
    if (!path || coop_sup > 4 || map < 100 || map >= 100 + COOP_N || !*(unsigned char *)0xAE1BFE) return C_FOPEN(path, mode);
    char want[24]; SPRINTF(want, "%s.stg", coopf[map - 100]);
    if (!ieq(base_name(path), want)) return C_FOPEN(path, mode);
    void *f = C_FOPEN(path, mode);
    if (!f) return f;
    if (!stg_buf) stg_buf = G_NEW(0x80000);
    if (!stg_buf) return f;
    u32 n = 0, r;
    while (n < 0x80000 && (r = C_FREAD(stg_buf + n, 1, 0x80000 - n, f)) > 0) n += r;
    C_FCLOSE(f);
    f = C_FOPEN(path, mode);
    if (n < 592 || n >= 0x80000 || *(i32 *)stg_buf != 0x3E9) return f;
    u32 cnt = *(u32 *)(stg_buf + 584);
    if (cnt > 1000 || 588 + cnt * 548 > n) return f;
    if (net) { coop_p2slot = -1; coop_army_lv = 0; coop_enm = 0; }   /* TEST40: coop_enm */
    if (net) { u32 h = 2166136261u; for (u32 q = 0; q < n; q++) { h ^= stg_buf[q]; h *= 16777619u; } coop_stg_crc = h; }   /* v98c: file check */
    /* TEST41 (Beedle, Lucretia 7 on test 39: the host has no Orc Sappers, so the camps can't be burnt - soft lock). The Crusaders
       installer's stage files (v92 set) still carry an old baked upgrade pass that turned some of the host's troops into another
       KIND. TEST42 (USER 2026-12-09): only these come back - Lucretia 7 Orc Sappers (were Orc H.Rider) and the Orc Axemen of
       Lucretia 10 / Regnier 12 (were Orc Heavy; "Orc Axemen are never upgraded"). The kind changes in Regnier 13 (Orc Sapper ->
       Orc H.Rider, Wyvern -> Dirigible), Kendal 16 / 17 (Sapper -> Longbow, Mortar -> H.Cavalry) and Gerald 9 (Sapper -> Longbow;
       the mission only needs the walls held) were ON PURPOSE (USER, earlier chats) - keep them. Restored: leader, skills, soldier,
       look, formation, job, troop type (table from scripts/crus_fix_table.py); the level is left, the rules below level and
       upgrade them as for every other troop. Only when the placement still holds the baked job. Same file on both PCs. */
    crus_restore(stg_buf, map, cnt);
    char **to = *(char ***)(0xA75198 + 0x5a0);
    if (!to || !to[0] || !to[1]) return f;
    int lv = coop_lvtab[map - 100], done = 0;
    for (u32 i = 0; i < cnt; i++) {
        unsigned char *t = stg_buf + 588 + i * 548;
        int j = *(short *)(t + 0x1c4);
        if (t[0x24] != 0 || !is_sup94(j)) continue;
        int nj = coop_sup ? sup_jobs[coop_sup][j >= 29 ? 1 : 0] : -1;
        if (nj < 0) continue;
        *(short *)(t + 0x1c4) = (short)nj;
        *(short *)(t + 0x194) = (short)*(i32 *)(0xA4A120 + nj * 12);
        *(short *)(t + 0x196) = (short)*(i32 *)(0xA4A120 + nj * 12 + 4);
        unsigned char *b = (unsigned char *)to[1] + nj * 0x14;
        *(i32 *)(t + 0x198) = b[0xD]; *(i32 *)(t + 0x19c) = b[0xE];
        *(i32 *)(t + 0x1c8) = *(i32 *)(to[0] + nj * 0x60 + 4);
        if (t[0x5b] < lv) t[0x5b] = (unsigned char)lv;
        i32 *sk = (i32 *)(t + 0x80);
        for (int k = 0; k < 8; k++) sk[k] = -1;
        for (int k = 0; k < 2; k++) if (sup_sk[nj][k * 2 + 1]) { sk[k * 2] = sup_sk[nj][k * 2]; sk[k * 2 + 1] = t[0x5b] * sup_sk[nj][k * 2 + 1] / 100; if (sk[k * 2 + 1] < 1) sk[k * 2 + 1] = 1; }
        done++;
    }
    if (!net) done += coop_looks(map, cnt);                 /* USER 2026-11-26: solo co-op too */
    if (net) {
        unsigned char *H = stg_buf + 8;                     /* header: +8 slot types[8], +0x10 team groups[8], +0x18 colours[8] */
        /* v100q (USER: Ellen's final mission too hard in co-op, scale her to ~30, the one before a little): host's army levels */
        /* v1.3 (USER test): Rupert 3/4 at least 25, Rupert 5 at least 35, Cirith 3 a little higher */
        { static const char p1f[][5] = { "0070", "0080", "1020", "1030", "1050", "6030", "6020" }; static const unsigned char p1l[] = { 25, 30, 25, 25, 35, 35, 30 };   /* v1.5 USER: Cirith 2 under-levelled */
          int mn = 0; for (int q = 0; q < 7; q++) if (ieq(coopf[map - 100], p1f[q])) mn = p1l[q];
          coop_p1min = mn;
          if (mn) for (u32 i = 0; i < cnt; i++) { unsigned char *t = stg_buf + 588 + i * 548; if (t[0x24] == 0 && t[0x5b] < mn) t[0x5b] = (unsigned char)mn; } }
        /* TEST16: the host's mission troops - Crusaders: level from the enemies (hero +2); all co-op: level-based upgrades */
        { int tl = coop_tgt_lv(map - 100), up = 0, rl = 0;
          for (u32 i = 0; i < cnt; i++) {
              unsigned char *t = stg_buf + 588 + i * 548;
              int j = *(short *)(t + 0x1c4);
              if (t[0x24] != 0 || j < 0 || j > 34 || t[0x5b] <= 1) continue;
              if (coop_rt[map - 100]) {
                  int nl = t[0x25] ? tl + 2 : tl, ol = t[0x5b];
                  if (nl > 99) nl = 99;
                  if (nl != ol) {
                      i32 *sk = (i32 *)(t + 0x80);
                      for (int k = 0; k < 4; k++) if (sk[k * 2] >= 0 && sk[k * 2 + 1] > 0) { int v = sk[k * 2 + 1] * nl / ol; if (v < 1) v = 1; if (v > 99) v = 99; sk[k * 2 + 1] = v; }
                      t[0x5b] = (unsigned char)nl; rl++;
                  }
              }
              if (!t[0x25]) { int u = up_lv(j, t[0x5b]); if (u != j) { stg_setjob(t, u); up++; } }   /* TEST53 (USER: Ellen's knights use the wrong model): the heroes' own troops keep their own job and look again (TEST46 undone) */
          }
          ls_log("co-op: host's mission troops - %d set to level %d, %d upgraded", rl, tl, up, 0); }
        coop_looks(map, cnt);   /* USER 2026-11-26: before P2's copies are made */
        int p2 = -1;
        /* v100q (USER go-ahead): missions with every slot holding troops. Cirith 4 (6040): enemy slot 7 (3 troops, team 1, never
           named by the script) merged into enemy slot 6 (team 1) -> slot 7 free. Morene 1 (5000): P2 takes allied AI slot 5
           (team of the host, never named by the script) together with its 5 troops. */
        if (ieq(coopf[map - 100], "6040") && H[7] == 3 && H[6] == 3 && H[8 + 7] == H[8 + 6]) {
            for (u32 i = 0; i < cnt; i++) { unsigned char *t = stg_buf + 588 + i * 548; if (t[0x24] == 7) t[0x24] = 6; }
            H[7] = 0;
        }
        if (ieq(coopf[map - 100], "5000") && H[5] == 3 && H[8 + 5] == H[8]) p2 = 5;
        /* v1.5 (USER: Rupert 6, Morene 2, Cirith 2 missing - all 8 slots used): free a slot that no script line names as a player
           by moving its troops to a slot of the same side. Rupert 6: enemy slot 7 holds only intro/cut-scene actors (disabled
           after their scenes) -> enemy slot 3 (named only by "all disabled", which disabled actors satisfy). Morene 2: slot 7 is the
           friendly cut-scene actors (Leinhart scene) -> the host's allied slot 1 (never named). Cirith 2: enemy slot 4 (5 troops,
           renewed out of sight) -> enemy slot 3 (named only as the observer of such renewals). */
        { int from = -1, to = -1;
          if (ieq(coopf[map - 100], "1060") && H[7] == 3 && H[3] == 3 && H[8 + 7] == H[8 + 3]) { from = 7; to = 3; }
          if (ieq(coopf[map - 100], "5020") && H[7] == 4 && H[1] == 3 && H[8 + 1] == H[8]) { from = 7; to = 1; }
          if (ieq(coopf[map - 100], "6020") && H[4] == 3 && H[3] == 3 && H[8 + 4] == H[8 + 3]) { from = 4; to = 3; }
          if (from > 0) {
              int mv = 0;
              for (u32 i = 0; i < cnt; i++) { unsigned char *t = stg_buf + 588 + i * 548; if (t[0x24] == from) { t[0x24] = (unsigned char)to; mv++; } }
              H[from] = 0;
              ls_log("co-op: stage slot %d (%d troops) merged into slot %d", from, mv, to, 0);
          } }
        /* v1.3 (USER: Cirith 4's orc sappers are useless, dark elf cavalry instead): the host's Orc Sapper troops -> Dark Elf Cavalry */
        if (ieq(coopf[map - 100], "6040")) for (u32 i = 0; i < cnt; i++) {
            unsigned char *t = stg_buf + 588 + i * 548;
            if (t[0x24] != 0 || *(short *)(t + 0x1c4) != 28) continue;
            int nj = 22;
            *(short *)(t + 0x1c4) = (short)nj;
            *(short *)(t + 0x194) = (short)*(i32 *)(0xA4A120 + nj * 12);
            *(short *)(t + 0x196) = (short)*(i32 *)(0xA4A120 + nj * 12 + 4);
            unsigned char *b = (unsigned char *)to[1] + nj * 0x14;
            *(i32 *)(t + 0x198) = b[0xD]; *(i32 *)(t + 0x19c) = b[0xE];
            *(i32 *)(t + 0x1c8) = *(i32 *)(to[0] + nj * 0x60 + 4);
            if (t[0x58]) t[0x58] = (unsigned char)*(i32 *)(0xA4A120 + nj * 12);
            i32 *sk = (i32 *)(t + 0x80); for (int k = 0; k < 8; k++) sk[k] = -1;
            ls_log("co-op: Cirith 4 sappers -> dark elf cavalry (placement %d)", (int)i, 0, 0, 0);
        }
        for (int k = 1; k < 8 && p2 < 0; k++) if (H[k] == 0) p2 = k;
        /* v100q (USER: Rupert 3/4/6, Walter 2, Morene 1/2/5, Cirith 2/3/4 missing): missions with all 8 slots in use - P2 takes
           an AI slot that has no troops at all (highest first) */
        for (int k = 7; k >= 1 && p2 < 0; k--) {
            if (H[k] != 3) continue;
            int used = 0;
            for (u32 i = 0; i < cnt && !used; i++) if (stg_buf[588 + i * 548 + 0x24] == k) used = 1;
            if (!used) p2 = k;
        }
        if (p2 > 0) {
            for (int o = 1; o < 8; o++) if (o != p2 && H[o] >= 3 && H[o] <= 5 && H[8 + o] != H[8]) coop_enm |= 1u << o;   /* TEST40 */
            /* enemies: +15% levels (at least +1; TEST26 USER: was +2) with two players (USER) */
            for (u32 i = 0; i < cnt; i++) {
                unsigned char *t = stg_buf + 588 + i * 548; int o = t[0x24];
                if (o < 8 && H[o] >= 3 && H[o] <= 5 && H[8 + o] != H[8]) {
                    int l = t[0x5b], l2 = l * 109 / 100;   /* TEST35 (USER: too difficult now): +9% (was +15%) */ if (l2 < l + 3) l2 = l + 3;   /* TEST33 (USER: officers now levelled - harder again): at least +3 */ if (l2 > 99) l2 = 99; t[0x5b] = (unsigned char)l2;
                }
            }
            /* TEST23 (USER): co-op levels. Hero = the enemies' average level (after the two-player raise above) + 2, player 2
               matches the host; Crusaders keep their own player levels (troops enemy median + 2, hero + 4). Every enemy troop
               is then at least the players' hero level + 2.
               TEST26 (USER 2026-11-21: levels felt high): + 1 instead of + 2 for the hero and for the enemies' minimum (Crusaders'
               own player levels unchanged), and the computer's ALLIED troops (same team as the host) are raised to the hero level. */
            {   int sum = 0, ne = 0, rt = coop_rt[map - 100], raised = 0, hr = 0, al = 0;
                /* TEST26 (USER: Gerald 5's Regnier is level 50+ on purpose - the player must run): the enemies' MEDIAN level, so one
                   very strong story troop does not lift the players' levels */
                unsigned char lvs[256];
                for (u32 i = 0; i < cnt; i++) {
                    unsigned char *t = stg_buf + 588 + i * 548; int o = t[0x24];
                    if (o < 8 && H[o] >= 3 && H[o] <= 5 && H[8 + o] != H[8] && t[0x5b] > 0 && t[0x5b] < 100 && ne < 256 && !is_struct(t)) { sum += t[0x5b]; lvs[ne++] = t[0x5b]; }
                }
                for (int a = 1; a < ne; a++) { unsigned char v = lvs[a]; int b = a - 1; while (b >= 0 && lvs[b] > v) { lvs[b + 1] = lvs[b]; b--; } lvs[b + 1] = v; }
                int E = ne ? lvs[ne / 2] : 1, HL = rt ? coop_tgt_lv(map - 100) + 2 : E + 1;
                if (HL > 97) HL = 97;
                /* TEST46 (USER, Swipez: Ellen 9 - player 2 died at once): where the host's army has a minimum level (Ellen 9: 30),
                   player 2 and the computer's allies get it too (P2 was at 24 next to a level 30 host); the enemies' floor stays
                   from their own levels */
                int HE = HL; if (!rt && coop_p1min > HL) HL = coop_p1min;
                /* Test 61e (USER 2026-12-19, Iddy + Korbes seamless story co-op: Rupert raised from his story level ~10 to 24 in
                   Rupert 1, saved into the campaign, 35 by Rupert 2; USER: "keep host's own story level"): in a seamless story
                   mission (host: a story mission loading / live; player 2: in a story lobby - the same test as ls_army's cs_story)
                   the host's own troops keep their levels. Player 2 already keeps his own (Co-op Story 23). */
                int cstory = (cs_host && (cs_pend || cs_live)) || (!net_is_host && cs_story_lobby());
                if (!rt && cstory) { coop_army_lv = HL; ls_log("co-op story: the host's own troops keep their story levels (co-op level would be %d)", HL, 0, 0, 0); }
                else if (!rt) {
                    for (u32 i = 0; i < cnt; i++) {
                        unsigned char *t = stg_buf + 588 + i * 548; int j = *(short *)(t + 0x1c4), ol = t[0x5b];
                        if (t[0x24] != 0 || j < 0 || j > 34 || ol < 1 || ol >= HL) continue;
                        i32 *sk = (i32 *)(t + 0x80);
                        for (int k = 0; k < 4; k++) if (sk[k * 2] >= 0 && sk[k * 2 + 1] > 0) { int v = sk[k * 2 + 1] * HL / ol; if (v > 99) v = 99; sk[k * 2 + 1] = v; }
                        t[0x5b] = (unsigned char)HL; hr++;
                    }
                    coop_army_lv = HL;
                }
                for (u32 i = 0; i < cnt; i++) {
                    unsigned char *t = stg_buf + 588 + i * 548; int o = t[0x24];
                    if (o < 8 && H[o] >= 3 && H[o] <= 5 && H[8 + o] != H[8] && t[0x5b] > 0 && t[0x5b] < HE + 3 && !is_struct(t)) { t[0x5b] = (unsigned char)(HE + 3 > 99 ? 99 : HE + 3); raised++; }   /* TEST33 (USER): hero + 3 (was + 1) */
                    else if (o > 0 && o < 8 && H[o] >= 3 && H[o] <= 5 && H[8 + o] == H[8] && t[0x5b] > 0 && t[0x5b] < HL) {   /* ally */
                        int ol = t[0x5b]; i32 *sk = (i32 *)(t + 0x80);
                        for (int k = 0; k < 4; k++) if (sk[k * 2] >= 0 && sk[k * 2 + 1] > 0) { int v = sk[k * 2 + 1] * HL / ol; if (v > 99) v = 99; sk[k * 2 + 1] = v; }
                        t[0x5b] = (unsigned char)HL; al++;
                    }
                }
                ls_log("co-op levels: enemies median %d, hero %d (%d host troops), enemies raised %d", E, HL, hr, raised); ls_log("co-op levels: %d allied troops raised to %d", al, HL, 0, 0);
                /* TEST33 (USER, Swipez: Ellen 2/3 officers die in 3-4 hits; Keaton: "once officer created, match troop level"): an officer's
                   level is its own byte in the stage record (+0xC4 + k*0x68 + 3, read at 0x55D541) and is 1 in every shipped mission, so
                   the raises above only reached the troop leaders. Every officer in the mission (enemies, computer allies and the
                   players' own troops' assist officers) now has its troop's leader level, skills scaled the same way. P2's troops get
                   theirs where they are filled (ls_army). Co-op only: Versus, Invasion and Hero Battle have no officers (USER). */
                {   int of = 0;
                    for (u32 i = 0; i < cnt; i++) {
                        unsigned char *t = stg_buf + 588 + i * 548; int o = t[0x24], L = t[0x5b], no = *(i32 *)(t + 0xc0);
                        if (o >= 8 || L < 2 || L > 99 || no < 1 || no > 2) continue;
                        for (int k = 0; k < no; k++) {
                            unsigned char *f = t + 0xc4 + k * 0x68; int ol = f[3];
                            if (f[0] == 0xff || ol >= L) continue;
                            if (ol < 1) ol = 1;
                            i32 *sk = (i32 *)(f + 0x28);
                            for (int q = 0; q < 4; q++) if (sk[q * 2] >= 0 && sk[q * 2 + 1] > 0) { int v = sk[q * 2 + 1] * L / ol; if (v > 99) v = 99; sk[q * 2 + 1] = v; }
                            f[3] = (unsigned char)L; of++;
                        }
                    }
                    ls_log("co-op levels: %d mission officers raised to their troop's level", of, 0, 0, 0);
                }
            }
            {   int hs = 0, ht = 0; add_sk = 1;   /* USER 2026-11-25: the host's mission troops get their job's skills (job_sk) */
                for (u32 i = 0; i < cnt; i++) { unsigned char *t = stg_buf + 588 + i * 548; int j = *(short *)(t + 0x1c4);
                    if (t[0x24] != 0 || j < 0 || j > 34 || t[0x5b] < 1) continue;
                    int c = job_sk(t, t[0x5b]); if (c) { hs += c; ht++; } }
                add_sk = 0;
                ls_log("co-op: host's mission troops - %d skills given or raised to their job's level (%d troops)", hs, ht, 0, 0); }
            /* v1.5.1 test 7 (USER 2026-12-01, Beedle: Gerald 8 co-op - both players' 3rd unit starts on the far side of the map):
               Crusaders missions mark spots for their scripts with "Dummy" troops (job 0, no soldier type). Gerald 8 (H0130) is
               the only one that gives one to the PLAYER (Dummy0, at the north end next to the late "fake" Gerald / Ellen / Rupert),
               so the host had it as a third troop and P2 got a copy. A human player's Dummy no longer starts on the field (a script
               can still bring it in) and so is not copied for P2. Computer dummies are left alone. */
            {   int dn = 0;
                for (u32 i = 0; i < cnt; i++) {
                    unsigned char *t = stg_buf + 588 + i * 548; int o = t[0x24];
                    if (o >= 8 || (H[o] != 1 && H[o] != 2) || !t[0x26] || *(short *)(t + 0x1c4) != 0 || *(short *)(t + 0x194) != -1) continue;
                    if (!((t[0] == 'D' || t[0] == 'd') && t[1] == 'u' && t[2] == 'm' && t[3] == 'm' && t[4] == 'y')) continue;
                    t[0x26] = 0; dn++;
                }
                if (dn) ls_log("co-op stage: %d player dummy placement(s) start off the field", dn, 0, 0, 0);
            }
            /* P2's start placements: copies of the host's army placements (owner 0, a leader, present at start) plus up to two
               support placements (USER: up to 2 supports, e.g. in the finals), next to the host's; filled from P2's army by ls_army */
            int maxid = 0, add = 0, sup = 0;
            for (u32 i = 0; i < cnt; i++) { int id = *(i32 *)(stg_buf + 588 + i * 548 + 0x20); if (id > maxid) maxid = id; }
            unsigned char *end = stg_buf + 588 + cnt * 548, *tail = end;
            u32 taillen = n - (u32)(end - stg_buf);
            unsigned char nw[10 * 548]; int nn = 0;
            for (u32 i = 0; i < cnt && nn < 10; i++) {
                unsigned char *t = stg_buf + 588 + i * 548;
                if (t[0x24] != 0 || !t[0x26]) continue;
                int j = *(short *)(t + 0x1c4);
                /* v1.3 (USER: Morene 5 gave P2 only the hero): the host's troops without an officer (leader 0) count too - hero
                   + up to 4 troops, plus up to two supports */
                if (is_sup(j) || j == 17 || j == 34) { if (sup >= 2) continue; sup++; }
                else if (nn - sup >= 5) continue;
                unsigned char *d = nw + nn * 548;
                for (int q = 0; q < 548; q++) d[q] = t[q];
                d[0x24] = (unsigned char)p2; d[0x25] = nn == 0 ? 1 : 0; d[0x5a] = 0xFF;
                /* TEST27: the network load no longer clears mission leaders in co-op (Keaton's fix), so P2's copies drop the
                   host troops' leaders here - P2's troops are led as before (by their own army), no second story hero */
                if (nn) d[0x58] = 0;
                *(i32 *)(d + 0x20) = maxid + 1 + nn;
                *(float *)(d + 0x48) += 500.0f; *(float *)(d + 0x4c) += 500.0f;
                nn++;
            }
            if (nn && n + nn * 548 < 0x80000) {
                for (u32 q = taillen; q-- > 0;) tail[nn * 548 + q] = tail[q];          /* make room after the troop list */
                for (int q = 0; q < nn * 548; q++) end[q] = nw[q];
                *(u32 *)(stg_buf + 584) = cnt + nn; n += nn * 548; add = nn;
                H[p2] = 2; H[8 + p2] = H[8]; if (!H[0x10 + p2]) H[0x10 + p2] = H[0x10] == 2 ? 3 : 2;
                coop_p2slot = p2; done++;
            }
            ls_log("co-op stage: P2 slot %d, %d placements (%d support)", p2, add, sup, 0);
        }
    }
    if (net && ieq(coopf[map - 100], "E1115")) { u32 n2 = k14_loop(n); if (n2 != n) { n = n2; done++; } }   /* test 23 */
    /* TEST44 (USER 2026-12-10, Beedle: in co-op "the only colour that works other than the default colour is yellow (player 2),
       player 1 always gets the default colour"): the battle setup 0x6B9260 takes the team colours from the stage FILE's header
       before ls_slot_types runs (v98) - Versus / Invasion get the lobby colours there through stg_colours, but the co-op path
       never did: the host's slot kept 0 (default) and P2's slot the fixed 2 / 3 set above. Now both players' lobby colours go
       into the header once P2's slot is known; ls_hdr_colours returns before any computer army in co-op (TEST26: computer
       armies keep the campaign colours - no clash moves). */
    if (net && coop_p2slot > 0) {
        unsigned char *H = stg_buf + 8;
        int c0 = H[0x10], c2 = H[0x10 + coop_p2slot];
        ls_hdr_colours(stg_buf + 4); done++;
        ls_log("co-op colours (stage header, 0 = default): host %d -> %d, player 2 %d -> %d", c0, H[0x10], c2, H[0x10 + coop_p2slot]);
    }
    if (!done) return f;
    void *g = temp_open(path, mode, stg_buf, n);
    if (!g) return f;
    C_FCLOSE(f);
    return g;
}

/* v95: co-op dialogue in sync. Act_CharSay / CharSayEx / OfficerSay / 0x548A00 wait for their message box, whose end depends on
   each PC's own voice playback -> the script would run differently on the two PCs. In network co-op the HOST decides: when a
   line is over on the host it puts marker (pid 0xFFFE, line number) into its next order bundle; every PC finishes that line
   on the turn the marker is executed (ls_can_step). Lines are numbered in the order they start (the same on both PCs). */
static void *say_act[32]; static i32 say_num[32];
int say_exec(char *act, int off, u32 orig)
{
    int (TC *f)(void *) = (int (TC *)(void *))orig;
    if (!ls_on) return f(act);   /* test 36: every network battle (was co-op only) - story maps in Invasion / Versus talk too */
    int k = -1, slot = -1;
    for (int i = 0; i < 32; i++) if (say_act[i] == act) { slot = i; break; }
    int fresh = *(i32 *)(act + off) == -1;
    if (slot < 0 || fresh) {
        if (slot < 0) { slot = say_started & 31; say_act[slot] = act; }
        say_num[slot] = say_started++;
    }
    k = say_num[slot];
    int r = f(act);
    if (k < say_done) return 0;                       /* the host's marker for this line has run */
    if (r == 0 && net_local_slot == 0 && say_sent <= k) {
        i32 v = k; ls_add(0xFFFE, (const unsigned char *)&v, 4); say_sent = k + 1;
    }
    return 1;
}

/* ---- v100p (USER: Invasion waves start immediately, no time to reposition): Act_Invasion_Cnt_End (0x54A840) starts the next
   wave. The maps' "count" (var Time = 4, counted down by a trigger with no delay) is over in a few frames. While the map is in its
   count phase (TimeCntSet == 1) the action now waits 20 s of battle frames (0xA62390 = lockstep turn on every PC). Mission end
   and skill set (TimeCntSet 0/2) are not delayed. Returning 1 = action still running (as Act_DelayTick). ---- */
static void *ivw_act; static u32 ivw_from; static int ivw_shown;
u32 inv_won_at;   /* v1.2: battle turn of the Invasion win (0 = not yet), reset by vic_check at each new battle */
/* v1.5.1 test 34 (USER 2026-12-07, Nokinsu's custom map 67_Camp_Ambush_Custom, 2 players: "he only done up to wave 20 and it
   continued past that"; "waves would start spawning before we'd killed the units from the current wave"):
   - the battle's length is in the map script (WaveNum checks copied from IceStorm: 28/29/30), not in the waves Map Forge's
     groups cover. inv_last = the last wave any wave line (action 185) reaches, kept by the asm wave table (inv_set, reset by
     inv_reset at ACT_INVASION_BEGIN). A wave start past it = no troop can come any more = the battle is won (iv_wait).
   - the game's own Invasion code only looks at troop ids 0-229 when a wave starts (0x54A840 loop, limit 0x54E6D0 = 230) and
     CON_PLAYER_TROOP_ALL_DISABLED (0x556660, the "wave beaten" check) skips ids 200 and up - his map's new troops had ids up to
     ~380. Both limits are 1000 in network Invasion battles now (0x54E6D7 always - only Invasion runs it; 0x5566C0 via cad_lim
     and inv_idlim, set per stage load: 1000 for Invasion, else 200 as shipped - campaign maps use ids 200+ for scripted extras). */
/* v1.5.1 test 34 (USER 2026-12-07: milkguy crashed loading Ruin, Roguelike Hero; dump: K2SoundManager::Impl::LoadWaveBank
   0x773DA7 reading wave-bank slot 0x4000, from K2TroopView::K2TroopView 0x862F83 for a troop of job 59): the troop sound table
   0xA77A90 (10 bytes a row: wave bank, cues) has the 56 original jobs only. Our jobs 56+ read other globals there (0xA77CC0+,
   heap counts and pointers) - a random wave-bank number, so any custom-job troop could crash a load depending on memory.
   The five readers (0x862F56 view ctor, 0x863DAC, 0x864580, 0x8641F9, 0x86471F) get the job through snd_job: our jobs -> their
   base job, anything else outside 0-55 -> Infantry (2). */
/* USER 2026-12-19 10:46 ("add the catapult's movement sound onto the tank ... at the moment the tank moves silently"): the Dwarf
   Battle Tank (job 72, base 13 = the Mortar: the crew's footstep loop hu_HumanMove) takes the Catapult's row 16 instead - move
   loop 18 hu_SiegeTroopMove (as the ballista / catapult), no charge / melee loop, victory hu_HumanVictory, same wave bank 11.
   Sounds are local to each PC (no effect on the lockstep). */
KTEXT int snd_job_c(int j) { if (j == TK_JOB) return 16; if (j == CN_JOB) return 4; /* Cannoneers: the Dwarves' troop sounds (H.Infantry row) */ j = job_base(j); return (j < 0 || j >= 56) ? 2 : j; }
KTEXT __attribute__((naked)) void snd_job(void)
{
    __asm__("movl $0x431F00, %eax\n\tcall *%eax\n\tcmpl $56, %eax\n\tjb 1f\n\tpushl %eax\n\tcall snd_job_c\n\taddl $4, %esp\n1:\n\tret");
}
KTEXT __attribute__((naked)) void cad_lim(void) { __asm__("cmpl inv_idlim, %eax\n\tret"); }   /* replaces cmp eax, 200 (flags for the jl) */
/* ---- TEST36 Roguelike Invasion, phase 1 (USER + Iddy 2026-11-22): Invasion variant 4. Player armies start the battle at level 1
   (skills scaled the same way) and gain 2 levels at every wave start; every wave each player's whole army gets one random upgrade
   and the enemy gets one random trait. All of it follows from (game seed, wave, player) - every PC works out the same picks on
   the same turn, nothing extra is sent. Upgrades stack: a troop's stats = its stats when first seen x the product of every pick
   so far. Phase 2 = the 3-choice overlay; until then the pick is automatic and shown on the "Wave N in" sign + the netlog. ---- */
#define RG_ON (want_mode == 1 && (inv_var & 4))
enum { RG_ATK, RG_DEF, RG_RES, RG_HP, RG_SIEGE, RG_GLASS, RG_LV3, RG_TROOP, RG_NALL };
#define RG_HERO (RG_ON && inv_var == 5)
#define RG_NP (RG_HERO ? RG_NALL : RG_TROOP)      /* Reinforcements only in the hero start variant */
static const char *const rg_pname[RG_NALL] = { "Attack +10%", "Defence +8%", "Elemental resist +15%", "HP +12%", "Charge/blast resist +12%", "Glass cannon", "+3 levels", "Reinforcements: a new troop joins" };
enum { RT_IRON, RT_BERSERK, RT_WARD, RT_HARD, RT_BRUTAL, RT_NT };
static const char *const rg_tname[RT_NT] = { "Ironclad", "Berserk", "Warded", "Hardened", "Brutal" };
KTEXT __attribute__((noinline)) static u32 rg_rand(u32 w, u32 who)
{
    u32 r = net_seed ^ 0x52474C4Bu ^ (w * 0x9E3779B1u) ^ (who * 0x85EBCA77u);
    r ^= r >> 15; r *= 0x2C1B3C6Du; r ^= r >> 12; r *= 0x297A2D39u; r ^= r >> 15;
    return r;
}
/* TEST36 phase 2: each wave a player is offered 3 different upgrades (from the seed) and picks one in the overlay; the pick travels
   as an order (pid 0xFFFC: player, wave, choice) so every PC stores it on the same turn. No pick by the time the wave starts =
   a random one of the three (also from the seed). The wave start freezes every player's pick for that wave. */
static signed char (*rg_pk)[64]; static int rg_frozen; static char *rg_pkbm;   /* [8][64], on the game heap (no .bss room) */
KTEXT __attribute__((noinline)) static void rg_chk(void)
{
    char *bm = *(char **)0xA62334;
    if (!rg_pk) { rg_pk = (signed char (*)[64])G_NEW(8 * 64); rg_pkbm = (char *)1; }
    if (bm == rg_pkbm) return;
    rg_pkbm = bm; rg_frozen = 0;
    for (int p = 0; p < 8; p++) for (int w = 0; w < 64; w++) rg_pk[p][w] = -1;
}
static int rg_ntroop(int w, int pl);
KTEXT __attribute__((noinline)) static void rg_offers(int w, int pl, int *o)
{
    int idx[RG_NP]; u32 r = rg_rand((u32)w, (u32)pl + 1);
    for (int i = 0; i < RG_NP; i++) idx[i] = i;
    for (int i = RG_NP - 1; i > 0; i--) { r = r * 1103515245u + 12345u; int j = (int)((r >> 16) % (u32)(i + 1)), x = idx[i]; idx[i] = idx[j]; idx[j] = x; }
    o[0] = idx[0]; o[1] = idx[1]; o[2] = idx[2];
    if (RG_HERO && (w & 1) && w > 0 && rg_ntroop(w - 1, pl) < 3 && o[0] != RG_TROOP && o[1] != RG_TROOP && o[2] != RG_TROOP) o[0] = RG_TROOP;   /* odd waves: one card brings a troop while any wait */
}
KTEXT static int rg_defc(int w, int pl) { return (int)(rg_rand((u32)w, (u32)pl + 50) % 3); }
KTEXT __attribute__((noinline)) static int rg_pick(int w, int pl)
{
    int o[3]; rg_chk(); rg_offers(w, pl, o);
    int c = (rg_pk && pl >= 0 && pl < 8 && w >= 0 && w < 64) ? rg_pk[pl][w] : -1;
    if (c < 0 || c > 2) c = rg_defc(w, pl);
    return o[c];
}
void rg_recv(int from, const unsigned char *d)       /* net.c bundle apply: pid 0xFFFC */
{
    rg_chk();
    if (!rg_pk) return;
    int pl = d[0], w = d[1], c = d[2];
    if (pl >= 8 || w >= 64 || c > 2 || w <= rg_frozen || rg_pk[pl][w] >= 0) return;
    rg_pk[pl][w] = (signed char)c;
    int o[3]; rg_offers(w, pl, o);
    ls_log("roguelike: player %d (slot %d) picked %s for wave %d", pl, from, (int)rg_pname[o[c]], w);
}
KTEXT static int rg_trait(int w) { return (int)(rg_rand((u32)w, 99) % RT_NT); }
/* multipliers after waves 1..w: m[0] attack, m[1] melee/missile taken, m[2] blast/charge taken, m[3] elements taken, m[4] HP */
KTEXT __attribute__((noinline)) static void rg_mult(int w, int pl, float *m)
{
    m[0] = m[1] = m[2] = m[3] = m[4] = 1.0f;
    for (int i = 1; i <= w && i <= 60; i++) {
        if (pl >= 0) switch (rg_pick(i, pl)) {
            case RG_ATK: m[0] *= 1.10f; break;
            case RG_DEF: m[1] *= 0.92f; break;
            case RG_RES: m[3] *= 0.85f; break;
            case RG_HP: m[4] *= 1.12f; break;
            case RG_SIEGE: m[2] *= 0.88f; break;
            case RG_LV3: case RG_TROOP: break;                  /* levels: rg_bonuslv; troops: rg_wave_start */
            default: m[0] *= 1.25f; m[1] *= 1.12f; m[2] *= 1.12f; m[3] *= 1.12f; break;   /* glass cannon */
        } else switch (rg_trait(i)) {
            case RT_IRON: m[1] *= 0.88f; break;
            case RT_BERSERK: m[0] *= 1.12f; break;
            case RT_WARD: m[3] *= 0.85f; break;
            case RT_HARD: m[2] *= 0.85f; break;
            default: m[0] *= 1.06f; m[1] *= 0.94f; break;   /* brutal */
        }
    }
    for (int k = 1; k <= 3; k++) if (m[k] < 0.25f) m[k] = 0.25f;   /* never more than 75% resistance (X13: past 100% breaks immunity) */
    if (m[0] > 6.0f) m[0] = 6.0f;
}
KTEXT __attribute__((noinline)) static int rg_ntroop(int w, int pl)   /* Reinforcements picked in waves 1..w (max 3) */
{
    int n = 0;
    for (int i = 1; i <= w && i <= 60 && n < 3; i++) if (rg_pick(i, pl) == RG_TROOP) n++;
    return n;
}
/* TEST38 hero start: a held-back troop - not on the field at the start (+0x26 = 0, enabled later like ACT_TROOP_ENABLE) and a random kind */
KTEXT __attribute__((noinline)) void rg_reserve(unsigned char *P, int r)
{
    P[0x26] = 0;
    stg_setjob(P, inv_pool[r % (int)sizeof inv_pool]);
}
KTEXT __attribute__((noinline)) static int rg_bonuslv(int w, int pl)   /* USER: a "+3 levels" card (in case the wave levels have to go) */
{
    int n = 0;
    for (int i = 1; i <= w && i <= 60; i++) if (rg_pick(i, pl) == RG_LV3) n += 3;
    return n;
}
/* troop stats: +0x18B8 melee attack, +0x18BC missile attack, +0x18C8..+0x18EC ten damage-taken factors.
   TEST48 (Swipes 2026-12-12, Invasion Roguelike: "we didn't increase in our damage, was doing very little melee damage with my
   main hero"; netlog: slot 0's troop attack 13 at level 4, 17 at level 42): the base was taken ONCE, the first time a troop
   was seen (wave 1, level ~4), and every wave / every level-up refresh wrote base x the picked multipliers back - so the stats
   the game rebuilt for the new level were thrown away and only the Attack +10% cards ever raised them. Now rg_apply keeps what
   it last wrote: a field that no longer holds that value was rebuilt by the game (level-up refresh 0x56C9B0 etc.), so it is the
   troop's new base. Same on every PC (same troops, same order). (Only a debug-key cheat 0x5B2667 and the archer volley, which
   restores its value within the same call, scale these fields in place.) RG_MAX 256 -> 1024: every troop of every slot is
   counted, and Nokinsu's map 67 has ~320 - the ones past 256 never got the wave multipliers. */
#define RG_MAX 1024
typedef struct { void *t; float a[2], d[10], wa[2], wd[10]; } rg_base;
static rg_base *rg_b; static int rg_n, rg_wave; static char *rg_bm;
KTEXT __attribute__((noinline)) static void rg_apply(char *t, const float *m)
{
    int k = -1;
    for (int i = 0; i < rg_n; i++) if (rg_b[i].t == t) { k = i; break; }
    float *f = (float *)(t + 0x18B8), *g = (float *)(t + 0x18C8);
    if (k < 0) {
        if (rg_n >= RG_MAX) return;
        k = rg_n++; rg_b[k].t = t;
        for (int q = 0; q < 2; q++) rg_b[k].a[q] = rg_b[k].wa[q] = f[q];
        for (int q = 0; q < 10; q++) rg_b[k].d[q] = rg_b[k].wd[q] = g[q];
    }
    rg_base *b = &rg_b[k];
    for (int q = 0; q < 2; q++) if (f[q] != b->wa[q]) b->a[q] = f[q];        /* rebuilt by the game since our last write */
    for (int q = 0; q < 10; q++) if (g[q] != b->wd[q]) b->d[q] = g[q];
    f[0] = b->a[0] * m[0]; f[1] = b->a[1] * m[0];
    g[0] = b->d[0] * m[1]; g[1] = b->d[1] * m[1];                             /* melee, missile */
    g[2] = b->d[2] * m[2]; g[3] = b->d[3] * m[2];                             /* explosion, charge */
    for (int q = 4; q < 10; q++) g[q] = b->d[q] * m[3];                       /* fire .. curse */
    for (int q = 0; q < 2; q++) b->wa[q] = f[q];
    for (int q = 0; q < 10; q++) b->wd[q] = g[q];
}
KTEXT static int rg_wavenum(void)
{
    void *sm = *(void **)0xA73540;
    return sm ? ((int (TC *)(void *, const char *))0x53C0E0)(sm, "WaveNum") : 0;
}
KTEXT __attribute__((noinline)) static int rg_owner(char *t)     /* index of the troop's player in the battle's player list */
{
    char *bm = *(char **)0xA62334;
    if (!bm) return 0;
    int np = ((int (TC *)(void *))0x466B10)(bm);
    for (int p = 0; p < np && p < 8; p++) {
        void *pl = ((void *(TC *)(void *, int))0x466AD0)(bm, p);
        int nt = pl ? ((int (TC *)(void *))0x4DE970)(pl) : 0;
        for (int k = 0; k < nt; k++) if (((char *(TC *)(void *, int))0x4DE990)(pl, k) == t) return p;
    }
    return 0;
}
void iv_troop(char *t, int pexp, int cur);
/* once per wave start (first player troop levelled by the wave action): every troop on the map gets its side's stacked multipliers */
KTEXT __attribute__((noinline)) static void rg_wave_start(void)
{
    char *bm = *(char **)0xA62334;
    int w = rg_wavenum();
    if (!bm || w < 1) return;
    if (bm != rg_bm) { rg_bm = bm; rg_n = 0; rg_wave = 0; }
    if (w == rg_wave) return;
    rg_wave = w;
    rg_chk(); if (rg_pk && w < 64) for (int q = 0; q < 8; q++) if (rg_pk[q][w] < 0) rg_pk[q][w] = (signed char)rg_defc(w, q);
    if (w > rg_frozen) rg_frozen = w;
    if (!rg_b) rg_b = (rg_base *)G_NEW(sizeof(rg_base) * RG_MAX);
    if (!rg_b) return;
    float em[5]; rg_mult(w, -1, em);
    int np = ((int (TC *)(void *))0x466B10)(bm), ne = 0, nh = 0;
    for (int p = 0; p < np && p < 8; p++) {
        void *pl = ((void *(TC *)(void *, int))0x466AD0)(bm, p);
        if (!pl) continue;
        int nt = ((int (TC *)(void *))0x4DE970)(pl), human = -1;
        for (int k = 0; k < nt; k++) {
            char *t = ((char *(TC *)(void *, int))0x4DE990)(pl, k);
            if (!t) continue;
            int id = ((int (TC *)(void *))0x4235F0)(t);
            if (human < 0) human = (((unsigned char (TC *)(void *, int))0x6AD270)((void *)0xA75198, id) & 0xFF) ? 1 : 0;
            if (human) { float m[5]; rg_mult(w, p, m); rg_apply(t, m); nh++; }
            else { rg_apply(t, em); ne++; }
        }
        /* v1.5.1 test 35 (USER 2026-12-07, Roguelike Hero: "the reinforcements didn't level up with the waves" - Dark Elf Archer
           still level 1 at wave 8): the wave action levels only the troops that were on the field at ACT_INVASION_BEGIN (its
           list 0xA75198+0x820). Reinforcements are held back then, so after arriving at their wave's level they never levelled
           again. Every player troop on the field (not the hero, not the Scout) now gets this wave's level here; iv_troop does
           nothing when the troop is already there (the listed ones are levelled by the wave action as before). */
        if (human == 1) for (int k = 1; k < nt; k++) {
            char *t = ((char *(TC *)(void *, int))0x4DE990)(pl, k);
            if (!t || !t[0x1932] || ((char (TC *)(void *))0x4237D0)(t) || ((int (TC *)(void *))0x431F00)(t) == 36) continue;
            iv_troop(t, 0, ((int (TC *)(void *))0x55E650)(t));
        }
        if (human == 1 && RG_HERO) {                       /* TEST38: bring in as many held-back troops as Reinforcements were picked */
            int want = rg_ntroop(w, p), have = 0;
            for (int k = 0; k < nt; k++) {
                char *t = ((char *(TC *)(void *, int))0x4DE990)(pl, k);
                if (!t || k == 0) continue;                  /* the hero troop is the player's first */
                /* v1.5.1 test 28 (USER 2026-12-06: "sometimes you'd get a scout ... the ability that the hero leader unit gets",
                   and it came in off the map): the hero's Scout (job 36) is a troop of its own in the player's list, held
                   back until the ability calls it. It was counted as a held-back reinforcement and switched on. Skipped now. */
                if (((int (TC *)(void *))0x431F00)(t) == 36) continue;
                if (have < want) {
                    if (!t[0x1932]) {
                        ((void (TC *)(void *, int))0x55DA70)(t, 1);
                        /* test 28 (USER: reinforcements came in at level 1 against level 15-16 enemies): it arrives at this
                           wave's level - the hero's (1 + 2 per wave + the "+3 levels" cards), HP and upgrades included */
                        iv_troop(t, 0, 1);
                        ls_log("roguelike wave %d: player %d reinforcement %d arrives, job %d", w, p, have + 1, ((int (TC *)(void *))0x431F00)(t));
                    }
                    have++;
                }
            }
        }
        if (human == 1) ls_log("roguelike wave %d: player %d gets %s", w, p, (int)rg_pname[rg_pick(w, p)], 0);
    }
    ls_log("roguelike wave %d: enemy trait %s (%d enemy / %d player troops updated)", w, (int)rg_tname[rg_trait(w)], ne, nh);
}
static char ivw_txt[200] = "Next wave in";
static int key_hit(int vk);
int ls_add(int pid, const unsigned char *data, int len);
static int rg_uiw = -1, rg_sel = -1, rg_uisec = -1, rg_uilast = -2;
#define RG_TXT 0x5247        /* HUD entry with this "variable" shows its text only (asm rg_hudv) */
KTEXT __attribute__((noinline)) static void rg_ui(void *sm, int el, int win)
{
    int w = ((int (TC *)(void *, const char *))0x53C0E0)(sm, "WaveNum");
    int lp = *(i32 *)(0xA75198 + 0x704); if (lp < 0 || lp > 7) lp = 0;
    typedef short (__attribute__((stdcall)) *fn_aks2)(int);
    fn_aks2 aks = *(fn_aks2 *)0x988404;                        /* GetAsyncKeyState: bit 0 = pressed since the last call */
    if (w != rg_uiw) { rg_uiw = w; rg_sel = -1; rg_uisec = -1; rg_uilast = -2; for (int k = 0; k < 3; k++) { aks('1' + k); aks(0x61 + k); } }
    int open = el < win - 30 - net_delay;          /* last second: the pick must reach every PC before the wave starts */
    if (open && rg_sel < 0 && w >= 0 && w < 64)
        for (int k = 0; k < 3; k++) if (((aks('1' + k) | aks(0x61 + k)) & 0x8001) != 0) {   /* the wave action only runs now and then: catch presses in between */
            unsigned char m[4] = { (unsigned char)lp, (unsigned char)w, (unsigned char)k, 0 };
            if (ls_add(0xFFFC, m, 4)) rg_sel = k;
            break;
        }
    int sec = (win - el + 29) / 30, st = rg_sel * 2 + open;
    if (sec == rg_uisec && st == rg_uilast) return;
    rg_uisec = sec; rg_uilast = st;
    char *hud = ((char *(TC *)(void *))0x54E800)(((void *(*)(void))0x426310)());
    if (!hud) return;
    void (TC *add)(void *, int, int, int, char *) = (void (TC *)(void *, int, int, int, char *))0x4531D0;
    ((void (TC *)(void *))0x54E750)(hud);
    int o[3]; rg_offers(w, lp, o);
    /* the HUD shows ONE variable box (the seconds) with its text under it, at a fixed place - so one entry, several lines (LF), smaller text */
    char *b = ivw_txt; int L;
    L = SPRINTF(b, "@(scale=0.7,0.7)Wave %d - enemy: %s\n", w, rg_tname[rg_trait(w)]);
    if (rg_sel >= 0) L += SPRINTF(b + L, "Chosen: %s", rg_pname[o[rg_sel]]);
    else {
        L += SPRINTF(b + L, open ? "Press 1, 2 or 3 to upgrade your army:" : "Random pick coming up:");
        for (int k = 0; k < 3; k++) L += SPRINTF(b + L, "\n%d  %s", k + 1, rg_pname[o[k]]);
    }
    char rg_hb[240]; int q = 0;                         /* the HUD runs the text through sprintf: double every % */
    for (int i = 0; ivw_txt[i] && q < 236; i++) { rg_hb[q++] = ivw_txt[i]; if (ivw_txt[i] == '%') rg_hb[q++] = '%'; }
    rg_hb[q] = 0;
    add(hud, 3, 228, 80, rg_hb);
}
static void ivw_setvar(void *sm, int id, int v)
{
    i32 *var = ((i32 *(TC *)(void *, int))0x53B4D0)(sm, id);
    if (var && *var == 0) ((void (TC *)(void *, int))0x517640)(var, v);
}
KTEXT int TC iv_wait(void *act)   /* test 34: KTEXT (was .text, which is full) */
{
    u32 fc = *(u32 *)0xA62390;
    void *sm = *(void **)0xA73540;
    int (TC *getv)(void *, const char *) = (int (TC *)(void *, const char *))0x53C0E0;
    int cnt = sm ? getv(sm, "TimeCntSet") : 0;
    inv_cp_apply();                                      /* test 35: per-wave Randomiser copies into the wave table (once) */
    int wv = *(i32 *)(0xA75198 + 0x800);                 /* the wave the next spawn uses (0x54A840 reads it, then adds 1) */
    if (cnt == 1 && inv_last > 0 && wv > inv_last) {     /* test 34: no wave line reaches this wave or any later one */
        if (!inv_won_at) { inv_won_at = fc ? fc : 1; ls_log("invasion: wave %d has no troops (the waves end at %d) - mission complete at turn %d", wv, inv_last, (int)fc, 0); }
        ivw_act = 0;
        return 0;
    }
    if (cnt == 1) {
        if (ivw_act != act || fc < ivw_from || fc - ivw_from > 100000) { ivw_act = act; ivw_from = fc; ivw_shown = 0; }
        u32 el = fc - ivw_from;
        u32 win = RG_ON ? 450 : 300;   /* TEST36 (USER): Roguelike +5 s to choose */
        if (RG_ON && el < win && getv(sm, "WaveSign") == 0) { ivw_setvar(sm, 3, (int)((win - el + 29) / 30)); rg_ui(sm, (int)el, (int)win); ivw_shown = 1; return 1; }
        if (el < win) {   /* v100q: 10 s (USER) */
            /* on-screen countdown once the map's own "Next Wave N" sign is over (WaveSign back to 0): script var 3 "Time"
               (the map's own counter, unused now) holds the seconds left, shown by the Act_VarDisplay HUD (0x4531D0).
               v100q: at the bottom centre above the SP bar (y 392 of 480) - at the top it covered the wave number (USER) */
            if (getv(sm, "WaveSign") == 0) {
                ivw_setvar(sm, 3, (int)((300 - el + 29) / 30));
                if (!ivw_shown) {
                    /* v100q (USER: timer and wave number still overlap - the position is not taken): take the map's own
                       "Next Wave N" sign down first and show one sign, "Wave N in <seconds>" */
                    char *hud = ((char *(TC *)(void *))0x54E800)(((void *(*)(void))0x426310)());
                    if (hud) {
                        ((void (TC *)(void *))0x54E750)(hud);
                        if (RG_ON) { int nw = getv(sm, "WaveNum"); int lp = *(i32 *)(0xA75198 + 0x704); if (lp < 0 || lp > 7) lp = 0;   /* TEST36: next wave's picks */
                            SPRINTF(ivw_txt, "Wave %d - foes %s, you %s - in", nw, rg_tname[rg_trait(nw)], rg_pname[rg_pick(nw, lp)]); }
                        else SPRINTF(ivw_txt, "Wave %d in", getv(sm, "WaveNum"));
                        ((void (TC *)(void *, int, int, int, char *))0x4531D0)(hud, 3, 228, 80, ivw_txt);
                    }
                    ivw_shown = 1;
                }
            }
            return 1;
        }
        if (ivw_shown) {
            ivw_setvar(sm, 3, 0);
            char *hud = ((char *(TC *)(void *))0x54E800)(((void *(*)(void))0x426310)());
            if (hud) ((void (TC *)(void *))0x54E750)(hud);
            ivw_shown = 0;
        }
    }
    ivw_act = 0;
    /* v1.2 (USER: Ruin completed to wave 30, "congratulations" shown, but no end / EXP screen): the maps' last trigger
       ("미션종료", WaveNum == 30 and Time == 0) shows text 9228 and runs this action once more. On the Xbox the wave counter
       then reached 31 and the Live end check (Xbox FUN_0021cd50) sent N_CMD_MISSION_COMPLETE - PC has no such check.
       Note it here (outside the count phase, wave 30+); vic_check sends the win ~5 s later. */
    if (sm && cnt == 0 && (getv(sm, "WaveNum") >= 30 || (inv_last > 0 && wv > inv_last)) && !inv_won_at) {   /* test 34: or the map's own last wave */ inv_won_at = fc ? fc : 1; ls_log("invasion: final wave cleared at turn %d - mission complete", (int)fc, 0, 0, 0); }
    return ((int (TC *)(void *))0x54A840)(act);
}

/* ---- v97: Invasion levelling for custom armies (USER: "hybrid"). The Xbox Invasion action 0x54A840 (IceStorm script) levels each
   player's troops to  P<n>exp / divisor + base  from InvasionHeroTable, which only knows the 11 Xbox heroes and 3 troops each.
   For any other hero or troop (v81 skipped them) a troop now gains the same number of levels relative to the level it started
   the battle with: start + P<n>exp / 15. Same steps as the action: leader level, troop HP, troop level, refresh, notify. ---- */
static void *iv_tp[64]; static int iv_start[64], iv_n; static char *iv_bm; static u32 iv_fc;
void iv_troop(char *t, int pexp, int cur)
{
    char *bm = *(char **)0xA62334;
    u32 fc = *(u32 *)0xA62390;
    if (!t || !bm) return;
    if (bm != iv_bm || fc < iv_fc) { iv_bm = bm; iv_n = 0; }
    iv_fc = fc;
    int k = -1;
    for (int i = 0; i < iv_n; i++) if (iv_tp[i] == t) { k = i; break; }
    if (k < 0) { if (iv_n >= 64) return; k = iv_n++; iv_tp[k] = t; iv_start[k] = cur; }
    /* v100: the team's best P<n>exp - an extra Invasion player (no P<n>exp in the map script) levels with the others */
    void *sm = *(void **)0xA73540;
    { extern int px_name(void *, const char *);   /* test 37: the start value while the Invasion reward is on */
      if (sm) for (int p = 1; p <= 6; p++) { char nm[12]; SPRINTF(nm, "P%dexp", p); int v = px_name(sm, nm); if (v > pexp) pexp = v; } }
    if (pexp < 0) pexp = 0;
    int L = iv_start[k] + pexp / 15;
    float hpm = 1.0f, rgm[5];
    if (RG_ON) {                                   /* TEST36: Roguelike - level 1 + 2 per wave, stacked HP upgrades */
        rg_wave_start();
        int w = rg_wavenum(), ow = rg_owner(t); L = 1 + 2 * (w > 1 ? w - 1 : 0) + rg_bonuslv(w, ow); if (L > 99) L = 99;
        rg_mult(w, ow, rgm); hpm = rgm[4];
    }
    if (L > 99) L = 99;
    if (L <= cur) return;
    void *plo = ((void *(TC *)(void *, int))0x597A80)(bm, ((int (TC *)(void *))0x4235F0)(t));
    void *ld = ((void *(TC *)(void *))0x55D940)(t);
    if (ld) ((void (TC *)(void *, int))0x4D4FD0)(ld, L);
    void *ti = ((void *(TC *)(void *))0x4A2940)((void *)0xA75198);
    int job = ((int (TC *)(void *))0x431F00)(t);
    int ns = ((int (TC *)(void *))0x488C30)(t);
    float hp = ((float (TC *)(void *, int, int, int, int))0x7A84D0)(ti, job, L, 1, 1) * (float)ns * hpm;
    ((void (TC *)(void *, float))0x54E880)(t, hp);
    ((void (TC *)(void *, int))0x56CB80)(t, L);
    ((void (TC *)(void *))0x56C9B0)(t);
    ((void (TC *)(void *, void *, int))0x56C850)(t, plo, L);
    /* v1.5.1 test 28 (USER: Roguelike Hero, a low-level Rupert army - "my SP stayed at 440 the entire time" up to level 8-10): the
       SP gauge's maximum (player +0x74, the clamp in AddResourceValue 0x4E09B0) is set once from the army at the start. When the
       player's hero troop (its first) levels here, the maximum follows the level as the campaign's does (0x6AA1C0: 350 + 30 per
       level above 1, at most 2300). Only ever raised. */
    {
        int np = ((int (TC *)(void *))0x466B10)(bm);
        for (int p = 0; p < np && p < 8; p++) {
            char *pl = ((char *(TC *)(void *, int))0x466AD0)(bm, p);
            if (!pl || ((int (TC *)(void *))0x4DE970)(pl) < 1 || ((char *(TC *)(void *, int))0x4DE990)(pl, 0) != t) continue;
            float mx = (float)(L - 1) * 30.0f + 350.0f; if (mx > 2300.0f) mx = 2300.0f;
            if (*(float *)(pl + 0x74) < mx) { ls_log("invasion: player %d hero level %d - SP maximum %d -> %d", p, L, (int)*(float *)(pl + 0x74), (int)mx); *(float *)(pl + 0x74) = mx; }
            break;
        }
    }
    if (RG_ON && rg_b) rg_apply(t, rgm);           /* TEST36: again after the level-up refresh, in case it rebuilt the stats */
}

/* ---- Battle Order prototype (USER idea 2026-11-20, build flag KUF_BO): the campaign briefing troop menu (menu 10,
   K2MenuBattle) opened over the MP army screen. Its roster = the selected army's troop vector, its slots = ours:
   hero fixed + 3 normal slots + 1 support slot (USER 2026-11-26). Opening/closing is done from the menu manager's result router
   (0x6F0CC0, outside the form loop); see notes/battle-order-briefing-menu.md. Menu-only, nothing in battle changes. */
volatile i32 bo_proto = 1;   /* USER 2026-11-20: tested OK (Iddy) -> on in every build from Test 25 */
volatile i32 bo_on __attribute__((section(".data")));     /* overlay requested/open: army screen input off */
volatile i32 bo_req __attribute__((section(".data")));    /* open on the next router tick */
volatile i32 bo_close __attribute__((section(".data")));  /* 1 cancel, 2 save: close on the next router tick */
volatile i32 bo_cool __attribute__((section(".data")));   /* router ticks the army screen still ignores keys after closing */
static i32 bo_handle __attribute__((section(".data"))); static i32 bo_wait __attribute__((section(".data")));
u32 *bo_rost __attribute__((section(".data")));             /* asm (menu 10 ctor): the roster passed instead of the campaign's */
static unsigned char bo_slots[5*8] __attribute__((section(".data")));
u32 bo_vec[3] __attribute__((section(".data")));
#define BO_SUP(ty) (((unsigned char (*)(int))0x5839F0)(ty) & 1)
KTEXT __attribute__((noinline)) static u32 *bo_army(void)
{
    char *pr = *(char **)0xA75ED0; i32 s = *(i32 *)0xAE1D7C;
    if (!pr || s < 0 || s > 2) return 0;
    return (u32 *)(pr + 0x1DC + s * 0x3C + 0x30);          /* {begin, end, cap} of troop pointers, [0] = hero */
}
KTEXT __attribute__((noinline)) static char *bo_troop(i32 rid)
{
    u32 *v = bo_army(); if (!v || rid < 0) return 0;
    for (char **p = (char **)v[0]; p < (char **)v[1]; p++) if (*p && *(i32 *)(*p + 0x20) == rid) return *p;
    return 0;
}
KTEXT __attribute__((noinline)) void bo_request(void)       /* asm: Battle Order pressed on the army screen */
{
    if (bo_on) return;
    bo_on = 1; bo_req = 1;
}
KTEXT __attribute__((noinline)) static void bo_open(void *mgr)
{
    u32 *v = bo_army(); i32 n = v ? (i32)((v[1] - v[0]) / 4) : 0;
    if (n < 2) { bo_on = 0; return; }
    char **t = (char **)v[0];
    for (i32 i = 0; i < n; i++) { *(i32 *)(t[i] + 0x20) = i; t[i][0x5C] = 1; }   /* roster ids 0.. (hero 0), all listed */
    for (i32 j = 0; j < 5; j++) {
        unsigned char *s = bo_slots + j * 8;
        *(short *)s = (short)j; *(short *)(s + 2) = j ? -1 : 0; *(short *)(s + 4) = -1; s[6] = j == 4; s[7] = j ? 1 : 0;   /* USER 2026-11-26: slot 4 = support (yellow) */
    }
    bo_rost = v; bo_wait = 0;
    bo_vec[0] = (u32)bo_slots; bo_vec[1] = bo_vec[2] = (u32)(bo_slots + 5 * 8);
    bo_handle = (i32)((void *(TC *)(void *, int, int, int, int, int, int, int, int))0x6EFDC0)(mgr, 10, 0, 0, 0, 0, 0, 0, 0);
    if (*(i32 *)((char *)mgr + 0x10) != 10) { bo_on = 0; return; }
    /* show today's order as calc_deploy takes it: the first 3 normal troops in slots 1-3, the first support in slot 4 */
    i32 k = 1, sup = 0;
    for (i32 i = 1; i < n; i++) {
        if (BO_SUP(*(i32 *)(t[i] + 0x44))) { if (!sup) { sup = 1; *(short *)(bo_slots + 4 * 8 + 2) = (short)i; } }
        else if (k < 4) { *(short *)(bo_slots + k * 8 + 2) = (short)i; k++; }
    }
}
/* USER 2026-11-26 ("reduce the normal slots to 4 (normal troop only) and make 1 yellow support unit only troop slot", hero +
   3 normal + 1 support): slots 1-3 take normal troops only, slot 4 a support troop only */
KTEXT __attribute__((noinline)) int bo_ok(unsigned char *slot, char *troop)   /* asm: may this troop go on this slot */
{
    return !BO_SUP(*(i32 *)(troop + 0x44)) == (slot != bo_slots + 4 * 8);
}
KTEXT __attribute__((noinline)) void bo_apply(void)          /* asm: "yes" on the save question */
{
    u32 *v = bo_army(); if (!v) { bo_close = 1; return; }
    char **t = (char **)v[0]; i32 n = (i32)((v[1] - v[0]) / 4), m = 1;
    char *nw[64]; if (n > 64 || n < 2) { bo_close = 1; return; }
    nw[0] = t[0];
    for (i32 j = 1; j < 5; j++) { char *o = bo_troop(*(short *)(bo_slots + j * 8 + 2)); if (o && o != t[0]) nw[m++] = o; }
    for (i32 i = 1; i < n; i++) {
        i32 used = 0; for (i32 q = 1; q < m; q++) if (nw[q] == t[i]) used = 1;
        if (!used && m < n) nw[m++] = t[i];
    }
    if (m != n) { bo_close = 1; return; }
    for (i32 i = 0; i < n; i++) { t[i] = nw[i]; *(i32 *)(t[i] + 0x20) = i; }
    bo_close = 2;
}
KTEXT __attribute__((noinline)) void bo_msgtxt(void *form, i32 msg)   /* asm: our wording for the menu's questions */
{
    if (msg == 2) {   /* B (USER: message 12 "Save" did nothing) -> message 2's OK / Cancel, worded Save / Don't Save */
        settext(((void *(TC *)(void *, int))0x819BA0)(form, 5), "Save");
        settext(((void *(TC *)(void *, int))0x819BA0)(form, 6), "Don't Save");
    }
    const char *s = msg == 2 ? "Save the new battle order?" : msg == 59 ? "Save this battle order?"
                  : msg == 61 ? "Some slots are empty. Keep going?" : msg == 60 ? "No other troop can go in this slot." : 0;
    if (!s) return;
    void *c = ((void *(TC *)(void *, int))0x819BA0)(form, 4);
    settext(c, s);
}
/* Test 58 (USER 2026-12-17: Elf Rangers may not learn Holy - "this would also involve some sort of check being needed because if you are
   changing from a longbow troop who has holy already or any troop for that matter the player needs to remove holy first"): the
   job change K2MenuTrpInfoAndBrck::ValidateJobChange 0x704640, at its requirement loop 0x70480C (every troop reaches it: soldier
   troops straight from 0x704757, heroes via job_pal): a change TO the Elf Ranger (65) of a troop that knows Holy (skill 11, any of
   its 4 skills 0x6AFD90) is refused with the game's "requirements" message box (0x6E66E0, 0x1E), worded "Elf Rangers cannot use
   Holy magic. Delete the Holy skill first." (form 4's text, as bo_msgtxt). */
KT2 __attribute__((used, noinline)) int rg_holy(char *menu, int job)
{
    if (job != 65 || !menu) return 0;
    char **e = ((char **(TC *)(void *, int))0x554050)(*(void **)(menu + 0x4c0), *(i32 *)(menu + 0x4e0));
    if (!e || !*e) return 0;
    int holy = 0;
    for (int k = 0; k < 4; k++) { short *sk = ((short *(TC *)(void *, int))0x6AFD90)(*e, k); if (sk && sk[0] == 11) holy = 1; }
    if (!holy) return 0;
    ((char (TC *)(void *, int))0x6E66E0)(menu, 0x1E);
    void *c = ((void *(TC *)(void *, int))0x819BA0)(menu, 4);
    if (c) settext(c, "Elf Rangers cannot use Holy magic. Delete the Holy skill first.");
    return 1;
}
/* Test 58b: Thane's Holy / Frontal either-or at LEARN time. The learn action (0x6FACD1) first asks the slot check 0x6F7DB0(skill)
   (thiscall menu; false -> warning 0x29 at 0x6FAD3F, no skill learnt). th_cfchk (hooked at 0x6F7DB0's entry): Thane's own troop
   (char 74, role 0) asking for Frontal (2) while knowing Holy (11), or Holy while knowing Frontal -> false and th_cf set; th_cfmsg
   (after the game's warning 0x29 at 0x6FAD3F) rewrites its text. */
static int th_cf __attribute__((section(".data")));
KT2 __attribute__((used, noinline)) int th_cfchk(char *menu, int skill)
{
    th_cf = 0;
    if (!menu || (skill != 2 && skill != 11)) return 0;
    char **e = ((char **(TC *)(void *, int))0x554050)(*(void **)(menu + 0x4c0), *(i32 *)(menu + 0x4ec));
    if (!e || !*e || *(i32 *)(*e + 0x28) != TH_CH || *(i32 *)(*e + 0x4c) != 0) return 0;
    for (int k = 0; k < 4; k++) {
        short *sk = ((short *(TC *)(void *, int))0x6AFD90)(*e, k);
        if (sk && sk[0] == (skill == 2 ? 11 : 2)) { th_cf = skill; return 1; }
    }
    return 0;
}
KT2 __attribute__((used, noinline)) void th_cfmsg(char *menu)
{
    int s = th_cf; th_cf = 0;
    if (!s || !menu) return;
    void *c = ((void *(TC *)(void *, int))0x819BA0)(menu, 4);
    if (c) settext(c, s == 2 ? "Thane can learn Holy or Frontal, not both. Delete Holy first to learn Frontal (Dwarves need it)."
                             : "Thane can learn Holy or Frontal, not both. Delete Frontal first to learn Holy (Paladins need it).");
}
/* Test 58i (USER 2026-12-17 22:38: "Thane still cannot learn frontal" after 58h added it to his list): the learn list builder
   0x6FEC60 drops every non-magic skill (id < 8) of a troop whose +0x5D is 0 unless 0x7069C0 finds it among the 3 skills of the troop's
   CURRENT job (0x6E1B20 -> 0x6E1B60(job, i)) - none of Thane's troop jobs on the way to the Dwarves uses Frontal, so it never showed.
   th_skok (0x7069C0 entry, bytes 558bec83ec18; thiscall menu, skill; ret 4): Frontal (2) on Thane's own troop -> shown. */
KT2 __attribute__((used, noinline)) int th_skok_c(char *menu, int skill)
{
    if (!menu || skill != 2) return 0;
    char **e = ((char **(TC *)(void *, int))0x554050)(*(void **)(menu + 0x4c0), *(i32 *)(menu + 0x4ec));
    return e && *e && *(i32 *)(*e + 0x28) == TH_CH && *(i32 *)(*e + 0x4c) == 0;
}
KT2 __attribute__((naked, used)) void th_skok(void)
{
    __asm__("pushal\n\tpushl 36(%esp)\n\tpushl %ecx\n\tcall th_skok_c\n\taddl $8, %esp\n\tmovl %eax, 28(%esp)\n\tpopal\n"
            "\ttestl %eax, %eax\n\tjz 1f\n\tmovb $1, %al\n\tret $4\n"
            "1:\n\tpushl %ebp\n\tmovl %esp, %ebp\n\tsubl $0x18, %esp\n\tpushl $0x7069C6\n\tret");
}
KT2 __attribute__((naked, used)) void th_slchk(void)   /* 0x6F7DB0 entry, bytes 558bec83ec14 (thiscall menu, skill; ret 4) */
{
    __asm__("pushal\n\tpushl 36(%esp)\n\tpushl %ecx\n\tcall th_cfchk\n\taddl $8, %esp\n\tmovl %eax, 28(%esp)\n\tpopal\n"
            "\ttestl %eax, %eax\n\tjz 1f\n\txorb %al, %al\n\tret $4\n"
            "1:\n\tpushl %ebp\n\tmovl %esp, %ebp\n\tsubl $0x14, %esp\n\tpushl $0x6F7DB6\n\tret");
}
KT2 __attribute__((naked, used)) void th_slmsg(void)   /* 0x6FAD3F, bytes 6a298b8db0feffff (push 0x29; mov ecx,[ebp-0x150]) */
{
    __asm__("pushl $0x29\n\tmovl -0x150(%ebp), %ecx\n\tmovl $0x6E66E0, %eax\n\tcall *%eax\n"
            "\tpushal\n\tpushl -0x150(%ebp)\n\tcall th_cfmsg\n\taddl $4, %esp\n\tpopal\n\tpushl $0x6FAD4C\n\tret");
}
KT2 __attribute__((naked, used)) void er_jchk(void)   /* 0x70480C, bytes c685a4feffff00 (mov byte [ebp-0x15C],0) */
{
    __asm__("pushal\n\tpushl -0x158(%ebp)\n\tpushl -0x150(%ebp)\n\tcall rg_holy\n\taddl $8, %esp\n\tmovl %eax, 28(%esp)\n\tpopal\n"
            "\ttestl %eax, %eax\n\tjz 1f\n\txorb %al, %al\n\tpushl $0x7049C0\n\tret\n"
            "1:\n\tmovb $0, -0x15C(%ebp)\n\tpushl $0x704813\n\tret");
}
KTEXT __attribute__((noinline)) int bo_block(void)            /* asm: army screen ignores input while the overlay is up */
{
    if (!bo_on && bo_cool <= 0) return 0;
    if (bo_req && ++bo_wait > 90) { bo_on = bo_req = 0; bo_wait = 0; return 0; }   /* router never ran: give the screen back */
    return 1;
}
KTEXT __attribute__((noinline)) int bo_tick(void *mgr)       /* asm: menu manager router entry; 1 = closed, 2 = closed + saved */
{
    if (bo_cool > 0) bo_cool--;
    if (bo_req) { bo_req = 0; bo_open(mgr); return 0; }
    if (!bo_close) return 0;
    i32 r = bo_close; bo_close = 0;
    if (*(i32 *)((char *)mgr + 0x10) == 10 || *(i32 *)((char *)mgr + 0x14) == bo_handle)   /* top form is menu 10 */
        ((int (TC *)(void *, int))0x6F0870)(mgr, *(i32 *)((char *)mgr + 0x14));
    bo_on = 0; bo_cool = 15;
    return r == 2 ? 2 : 1;
}
