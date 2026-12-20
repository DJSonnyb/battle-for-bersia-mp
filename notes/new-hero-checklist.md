# New hero checklist (USER 2026-12-17: "remember these points for any new heroes if we add more at a future date")

Lessons from Thane (character 74, Test 58). A new hero character (CharInfo row past the game's 69) needs ALL of these, or it
falls back to something wrong:

1. **Name everywhere** - the hero name of a unit type, 0x6AACE0, is a jump table over 26..68 only. A new type returns 0 and the
   callers fall back: the battle / stage troop name (0x6AABD0) shows the troop's JOB name ("Infantry"), the army record rebuild
   (0x6B33B4) and the solo army fill (0x6B497E) give "Text Not Found" in the Barracks troop list. Add the type to
   thane.c th_hname (the hook at 0x6AACE0). Picker / descriptor names go through 0x808AA0 (eq.c tx_get, text id 59998 style).
2. **Pictures** - body / portrait names come from nch_src (eq.c); the army picker asks for LOOK 0, so eq.c bfb_pic must force the
   hero's own look for every kind (Thane: 5). Render the Barracks body picture with scripts/tools/barracks_pics.py (eye-level
   camera YAW 150 / PITCH 3 - USER: "the new ones look much better oriented") and give it its own bfb_t row / bfb_rect.
3. **Skill list** - a character with no LeaderGeneration row has NO learn list; v57 then adds only Holy. Give the hero a list in
   eq.c learn_list_c (Thane = Rupert's row 36, Holy / Frontal either-or).
4. **Job changes** - ValidateJobChange keeps a hero troop in its troop type; any extra job (Thane -> Dwarves) goes through
   thane.c th_jobpal (type check waived, skill requirements still checked at 0x70480C).
5. **Class / model** - nchars row (eq.c), factory case (nch_case), the class constructor's hard-coded character (th_ctorP / R,
   dw_ctor, eg_ctor pattern), K2UnitJob row (uj_get extra rows past 72), army builder (thane.c army_new / th_bswitch), chapter /
   voice bank (make_kuf rn_chap), voice cue list (th_svoice), look at every battle load (rn_recname).
6. **Report tables** - anything indexed by job or character with a fixed size (K2ReportCenter rc_job, sound table snd_job ...).
