#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
if [ "$(id -u)" = 0 ]; then
    echo "Execute sem sudo." >&2
    exit 1
fi
if [ ! -e wine.tar.gz ]; then
    curl -fL --proto '=https' --proto-redir '=https' \
        https://codeload.github.com/ValveSoftware/wine/tar.gz/a47c73f52fd7b2efafc1c560710f3a5099ae51e0 -o wine.tar.gz
fi
echo 'b93c1f6dce3c082b21b08d2dd8ab129c4a25ada741deead3267ebbadd532097f  wine.tar.gz' | sha256sum -c -
destino="$PWD"
tmp=$(mktemp -d "$destino/build.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
tar -xzf wine.tar.gz -C "$tmp"
cd "$tmp/wine-a47c73f52fd7b2efafc1c560710f3a5099ae51e0"
patch -p1 < "$destino/wine-rsa-keylength.patch"
./autogen.sh
./configure --enable-archs=x86_64,i386 --disable-tests --without-x --without-wayland --without-vulkan
make -j"${JOBS:-4}" dlls/bcrypt/i386-windows/bcrypt.dll
i686-w64-mingw32-strip --strip-debug -o "$destino/bcrypt-compilada.dll" dlls/bcrypt/i386-windows/bcrypt.dll
sha256sum "$destino/bcrypt-compilada.dll"
