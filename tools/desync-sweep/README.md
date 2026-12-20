Desync sweep (2026-12-09): every uploaded KUF_netlog with a DESYNC line; host / client logs paired by (turn, both hashes);
the flight recorders compared turn by turn to find the first difference (16-bit troop hashes, RNG, command hash), then the
per-troop columns (x, height, z, hp, state) at that turn. Inputs: /tmp/nl_paths.txt (list of netlog paths).
  python3 parse.py && python3 cmp.py && python3 enrich.py
