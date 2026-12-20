Simulator for net/heal.c (test 40 self-healing). Two PCs (host A, client B) in lockstep with order delay 5, mocked troops /
soldiers / views. `python3 gen.py && gcc -O1 -w -o hl main.c pcA.c pcB.c && ./hl N` for scenario N:
0 client soldier drifts, 1 host soldier drifts, 2 soldier gone on the client only (cannot heal - stops after 3 tries),
3 two drifts while the host's order bundle is full for a while (+ view turn state), 4 twelve soldiers in six troops, 5 Urukubarr's momentum flag set on the client only (ogre.c: healed before the vector moves him).
Expected: "worlds identical at the end: YES" for 0, 1, 3, 4, 5 and host / client logging the same decisions.
