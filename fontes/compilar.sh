#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
if [ "$(id -u)" = 0 ]; then
    echo "Execute sem sudo." >&2
    exit 1
fi
case "${1:-11-14}" in
    11-14)
        commit=a47c73f52fd7b2efafc1c560710f3a5099ae51e0
        sha=b93c1f6dce3c082b21b08d2dd8ab129c4a25ada741deead3267ebbadd532097f
        arquivo=wine.tar.gz
        saida=bcrypt-compilada.dll ;;
    11-19)
        commit=7f082c6bc0fefc57c20b6081f65046a22ee8441e
        sha=228232c4d7dc8a889745842668c619b764166fc18c534a8b55cc89b315ce16b9
        arquivo=wine19.tar.gz
        saida=bcrypt-11-19-compilada.dll ;;
    *) echo "Versão sem receita de compilação: $1" >&2; exit 2 ;;
esac
if [ ! -e "$arquivo" ]; then
    curl -fL --proto '=https' --proto-redir '=https' \
        "https://codeload.github.com/ValveSoftware/wine/tar.gz/$commit" -o "$arquivo"
fi
echo "$sha  $arquivo" | sha256sum -c -
destino="$PWD"
tmp=$(mktemp -d "$destino/build.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
tar -xzf "$arquivo" -C "$tmp"
cd "$tmp/wine-$commit"
if [ "$arquivo" = wine19.tar.gz ]; then
    echo "d3f5fd9243a244ae3e3cdcdd43fb222f6f6ad9513b9125912dea9c78f76afd76  $destino/ge-upstream.patch" | sha256sum -c -
    patch --fuzz=0 -p1 < "$destino/ge-upstream.patch"
fi
patch --fuzz=0 -p1 < "$destino/wine-rsa-keylength.patch"
./autogen.sh
./configure --enable-archs=x86_64,i386 --disable-tests --without-x --without-wayland --without-vulkan
make -j"${JOBS:-4}" dlls/bcrypt/i386-windows/bcrypt.dll
i686-w64-mingw32-strip --strip-debug -o "$destino/$saida" dlls/bcrypt/i386-windows/bcrypt.dll
sha256sum "$destino/$saida"
