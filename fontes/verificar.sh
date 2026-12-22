#!/bin/bash
set -euo pipefail
if [ "$#" -ne 2 ] || [ "$(id -u)" = 0 ]; then
    echo 'Uso (sem sudo): bash fontes/verificar.sh /pasta/GE-original /pasta/GE-corrigido' >&2
    exit 2
fi
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
i686-w64-mingw32-gcc "$(dirname "$0")/consulta.c" -o "$tmp/consulta.exe" -lbcrypt
export WINEDLLOVERRIDES='mscoree,mshtml=' WINEDEBUG=-all
for i in 1 2; do
    dir=${!i}
    test -x "$dir/files/bin/wine" || { echo "Wine ausente em $dir" >&2; exit 2; }
    export WINEPREFIX="$tmp/pfx$i"
    echo "Testando $dir"
    rc=0
    "$dir/files/bin/wine" "$tmp/consulta.exe" || rc=$?
    "$dir/files/bin/wineserver" -w
    if [ "$i" = 2 ] && [ "$rc" != 0 ]; then
        echo "A consulta falhou na cópia corrigida." >&2
        exit 1
    fi
done
