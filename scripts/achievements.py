# Battle for Bersia MP achievements (v1.5.1 test 14, USER 2026-12-03: "in game achievements (centered around the MP modes) ...
# the achievements, the number ... and the icon designs up to you").
# One list for the game (make_kuf.py -> net/achs.inc), the icon art (scripts/ach_art.py) and the launcher.
# Every achievement = one stat reaching a target. Stats are counted by net.c ach_battle() at the end of each online battle
# (result 8 win / 0xF loss), on the player's own PC, and kept in Documents\KUF2 Heroes\BFB_Achievements.dat.

STATS = [
    'BATTLES',      # online battles finished (win or loss)
    'WINS',         # online battles won (any mode)
    'VS_WINS',      # Versus wins (Hero Battle included)
    'TEAM_WINS',    # Versus wins with at least one team-mate
    'FFA4_WINS',    # Versus wins with no team-mate and 4+ players
    'FFA6_WINS',    # Versus wins with no team-mate and 6 players
    'HOSTED',       # online battles finished as the host
    'HOST6',        # 6-player Versus battles finished as the host
    'HB_WINS',      # Hero Battle wins
    'INV_WINS',     # Invasion wins
    'INV_MIN',      # most minutes survived in one Invasion battle
    'ROGUE_WINS',   # Invasion wins with the Roguelike hero start
    'EHERO_KO',     # enemy heroes knocked out in Invasion
    'COOP_WINS',    # co-op missions completed
    'COOP_DIST',    # different co-op missions completed
    'COOP_CAMP',    # heroes whose co-op missions are all completed
    'CUSTOM',       # battles finished on a custom map
    'CUSTOM_HOST',  # battles finished on a custom map as the host
    'SPIRAL_WINS',  # wins on 9_Spiral
    'HEROES',       # different heroes won with
    'ENCA',         # battles finished leading Encablossa troops
    'DWARF',        # battles finished with a Dwarf troop
    'STREAK',       # current run of wins
    'BEST_STREAK',  # best run of wins
]

# tier: 0 bronze, 1 silver, 2 gold. icon: the symbol on the badge (scripts/ach_art.py).
ACH = [
    # key            tier stat           target name                     description                                         icon
    ('first_steps',  0, 'BATTLES',       1,  'First Steps',            'Finish an online battle.',                           'banner'),
    ('open_house',   0, 'HOSTED',        1,  'Open House',             'Host an online battle and see it through.',          'castle'),
    ('first_blood',  0, 'VS_WINS',       1,  'First Blood',            'Win a Versus battle.',                               'swords'),
    ('brothers',     0, 'TEAM_WINS',     1,  'Brothers in Arms',       'Win a Versus battle on a team.',                     'shields'),
    ('duel',         0, 'HB_WINS',       1,  "Champion's Duel",        'Win a Hero Battle.',                                 'helmet'),
    ('shoulder',     0, 'COOP_WINS',     1,  'Shoulder to Shoulder',   'Complete a co-op mission.',                          'shields'),
    ('uncharted',    0, 'CUSTOM',        1,  'Uncharted Ground',       'Finish a battle on a custom map.',                   'scroll'),
    ('hero_slayer',  0, 'EHERO_KO',      1,  'Hero Slayer',            'Knock out an enemy hero in Invasion.',               'skull'),
    ('mountain',     0, 'DWARF',         1,  'Mountain Folk',          'Take Dwarves into an online battle.',                'hammer'),
    ('strange',      0, 'ENCA',          1,  'Strange Bedfellows',     'Lead the Encablossa in an online battle.',           'claw'),
    ('hold_line',    0, 'INV_MIN',       15, 'Hold the Line',          'Survive 15 minutes in one Invasion battle.',         'tower'),
    ('veteran',      1, 'BATTLES',       25, 'Veteran',                'Finish 25 online battles.',                          'banner'),
    ('warlord',      1, 'VS_WINS',       10, 'Warlord',                'Win 10 Versus battles.',                             'swords'),
    ('full_house',   1, 'HOST6',         1,  'Full House',             'Host a 6-player Versus battle and see it through.',  'castle'),
    ('last_one',     1, 'FFA4_WINS',     1,  'Last One Standing',      'Win a free-for-all with 4 or more players.',         'crown'),
    ('repelled',     1, 'INV_WINS',      1,  'Invasion Repelled',      'Win an Invasion battle.',                            'tower'),
    ('wall',         1, 'INV_MIN',       30, 'Unbreakable Wall',       'Survive 30 minutes in one Invasion battle.',         'tower'),
    ('cartographer', 1, 'CUSTOM_HOST',   1,  'Cartographer',           'Host a battle on a custom map.',                     'scroll'),
    ('on_a_roll',    1, 'BEST_STREAK',   3,  'On a Roll',              'Win 3 online battles in a row.',                     'flame'),
    ('guild',        1, 'HEROES',        5,  "Heroes' Guild",          'Win with 5 different heroes.',                       'helmet'),
    ('spiral',       1, 'SPIRAL_WINS',   1,  'Into the Spiral',        'Win a battle on 9_Spiral.',                          'spiral'),
    ('rogue',        1, 'ROGUE_WINS',    1,  'Rogue',                  'Win an Invasion with the Roguelike hero start.',     'dice'),
    ('head_hunter',  1, 'EHERO_KO',      10, 'Head Hunter',            'Knock out 10 enemy heroes in Invasion.',             'skull'),
    ('comrades',     1, 'COOP_DIST',     10, 'Comrades',               'Complete 10 different co-op missions.',              'shields'),
    ('legend',       2, 'VS_WINS',       50, 'Legend of Bersia',       'Win 50 Versus battles.',                             'crown'),
    ('king',         2, 'FFA6_WINS',     1,  'King of the Hill',       'Win a 6-player free-for-all.',                       'crown'),
    ('master',       2, 'HEROES',        11, 'Master of Heroes',       'Win with all 11 heroes.',                            'helmet'),
    ('unstoppable',  2, 'BEST_STREAK',   10, 'Unstoppable',            'Win 10 online battles in a row.',                    'flame'),
    ('saga',         2, 'COOP_CAMP',     1,  'Saga Complete',          "Complete every co-op mission of one hero's campaign.", 'book'),
    ('bulwark',      2, 'INV_WINS',      10, 'Bulwark of Bersia',      'Win 10 Invasion battles.',                           'tower'),
    ('centurion',    2, 'BATTLES',       100,'Centurion',              'Finish 100 online battles.',                         'banner'),
]

assert len(STATS) <= 32 and len(ACH) <= 48
for a in ACH: assert a[2] in STATS, a


def c_include():
    """net/achs.inc for net.c"""
    out = ['/* generated by scripts/make_kuf.py from scripts/achievements.py - do not edit */']
    for i, s in enumerate(STATS): out.append('#define AS_%s %d' % (s, i))
    out.append('#define AS_N %d' % len(STATS))
    out.append('#define ACH_N %d' % len(ACH))
    esc = lambda t: t.replace('\\', '\\\\').replace('"', '\\"')
    rows = ['    { %d, %d, %d, "%s", "%s" }' % (STATS.index(a[2]), a[1], a[3], esc(a[4]), esc(a[5])) for a in ACH]
    out.append('static ach_def ach_defs[ACH_N] __attribute__((section(".ktext_d"))) = {\n' + ',\n'.join(rows) + '\n};')
    return '\n'.join(out) + '\n'


def launcher_include():
    """launcher/ach_list.inc for the launcher's Achievements page (wide strings)"""
    esc = lambda t: t.replace('\\', '\\\\').replace('"', '\\"')
    out = ['/* generated by launcher/build_launcher.sh from scripts/achievements.py - do not edit */',
           '#define ACH_N %d' % len(ACH), '#define ACH_STATS %d' % len(STATS)]
    for i, s in enumerate(STATS): out.append('#define AS_%s %d' % (s, i))
    rows = ['    { %d, %d, %d, L"%s", L"%s" }' % (STATS.index(a[2]), a[1], a[3], esc(a[4]), esc(a[5])) for a in ACH]
    out.append('static const struct { int st, tier, target; LPCWSTR name, desc; } ach_defs[ACH_N] = {\n' + ',\n'.join(rows) + '\n};')
    return '\n'.join(out) + '\n'


if __name__ == '__main__':
    import sys
    if len(sys.argv) > 2 and sys.argv[1] == 'launcher':
        open(sys.argv[2], 'w').write(launcher_include())
