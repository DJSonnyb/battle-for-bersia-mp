#!/bin/sh
# Runs the launcher's real check_thread (launcher.c) natively against scripted GitHub answers (10 scenarios, see harness.c).
# list.json / latest.json: real GitHub replies saved 2026-12-10.
set -e
cd "$(dirname "$0")"; T=$(mktemp -d)
sed -e 's/^#define IMP __declspec(dllimport)/#define IMP/' -e 's/^#define WINAPI __stdcall/#define WINAPI/' -e 's/^void start(void)/void launcher_start(void)/' \
    -e 's/^#define LAUNCHER_VER LV_S(LV_MAJ, LV_MIN, LV_PAT)/#define LAUNCHER_VER L"test"/' ../launcher.c > "$T/lc.c"
cp harness.c list.json latest.json "$T/"; cd "$T"
printf 'v1.5.1-test43\n' > tag.txt; printf 'v1.5.1 Test 43 (testers only)\n' > title.txt; printf 'v1.5.01\n' > stag.txt; printf 'Battle for Bersia MP v1.5.01\n' > stitle.txt
printf '{"message":"API rate limit exceeded"}' > rl.json
sed 's/BattleForBersiaLauncher-1.0.6.exe/BattleForBersiaLauncher-1.0.10.exe/g' list.json > list_l1010.json
python3 - <<'PY'
import re
s=open('lc.c').read(); h=open('harness.c').read()
names=set(re.findall(r'^IMP\s+[^(]*?\b(\w+)\s*\(',s,re.M)) | {'GetTextExtentPoint32W'}
defined=set(re.findall(r'\b(\w+)\s*\([^;{]*\)\s*\{',h))
open('stubs.c','w').write('#include <stdio.h>\n#include <stdlib.h>\n'+''.join('void %s(void){ fprintf(stderr,"UNEXPECTED CALL %s\\n"); abort(); }\n'%(n,n) for n in sorted(names-defined)))
PY
clang -w -fshort-wchar -fno-builtin -O0 -I"$OLDPWD/.." -c harness.c -o harness.o && clang -w -c stubs.c -o stubs.o
for i in 1 2 3 4 5; do miss=$(clang -o harness harness.o stubs.o 2>&1 | grep -o "undefined reference to \`[A-Za-z0-9_]*'" | sed "s/.*\`//; s/'//" | sort -u); [ -z "$miss" ] && break
  for n in $miss; do echo "void $n(void){ fprintf(stderr,\"UNEXPECTED CALL $n\\n\"); abort(); }" >> stubs.c; done; clang -w -c stubs.c -o stubs.o; done
./harness | grep -v "^api\.\|^raw\.\|crusaders:"
