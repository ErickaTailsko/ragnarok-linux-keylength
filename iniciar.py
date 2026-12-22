"""Use no atalho do Ragnarok da Steam: python3 "/caminho/iniciar.py" %command%"""
from pathlib import Path
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

DLL = Path("files/lib/wine/i386-windows/bcrypt.dll")
SO = Path("files/lib/wine/i386-unix/bcrypt.so")
ORIGINAL = "885c0099136e4ce245728c8d943e6d096e2e6edc0365f2d8fb92c6b703d04061"
BACKEND = "aa21d596ed24acce738dc7d56752292c91ba53bf330d02bc944d8432b9a5209b"
NOVA = "44e5350f412184a65a1d062f769cabfdb4c711b9bd6c979543010465892a0b17"
PACOTE = Path(__file__).resolve().parent


def conferir(arquivo, esperado):
    if not arquivo.is_file() or hashlib.sha256(arquivo.read_bytes()).hexdigest() != esperado:
        raise SystemExit(f"Arquivo ausente ou versão incompatível: {arquivo}")


def preparar(origem, compilada=False):
    if os.geteuid() == 0:
        raise SystemExit("Execute sem sudo.")
    origem = origem.resolve()
    if not (origem / "proton").is_file() or (origem / "version").read_text().split()[-1] != "GE-Proton11-14":
        raise SystemExit("Este pacote requer GE-Proton11-14.")
    conferir(origem / DLL, ORIGINAL)
    conferir(origem / SO, BACKEND)
    if compilada:
        nova = PACOTE / "fontes/bcrypt-compilada.dll"
        if not nova.is_file():
            raise SystemExit("Execute bash fontes/compilar.sh antes de usar --compilada.")
        digest = hashlib.sha256(nova.read_bytes()).hexdigest()
    else:
        nova = PACOTE / "bin/bcrypt.dll"
        conferir(nova, NOVA)
        digest = NOVA
    base = Path.home() / ".local/share/ro-keylength"
    base.mkdir(parents=True, mode=0o700, exist_ok=True)
    destino = base / ("GE-Proton11-14-" + digest[:16] if compilada else "GE-Proton11-14-v1")
    if not destino.exists():
        if base.resolve().is_relative_to(origem):
            raise SystemExit("O destino deve ficar fora do Proton original.")
        with tempfile.TemporaryDirectory(dir=base) as temp:
            copia = Path(temp) / "proton-copia"
            subprocess.run(["cp", "-a", "--reflink=auto", "--", str(origem), str(copia)], check=True)
            alvo = copia / DLL
            if alvo.is_symlink() or not alvo.resolve().is_relative_to(copia.resolve()):
                raise SystemExit("Destino inesperado dentro do Proton. Instalação cancelada.")
            alvo.unlink()
            shutil.copyfile(nova, alvo)
            alvo.chmod(0o555)
            conferir(alvo, digest)
            copia.rename(destino)
    conferir(destino / DLL, digest)
    conferir(destino / SO, BACKEND)
    if not (destino / "proton").is_file():
        raise SystemExit("Cópia incompleta do Proton.")
    return destino


def main(args):
    compilada = args[:1] == ["--compilada"]
    if compilada:
        args = args[1:]
    if len(args) == 2 and args[0] == "--preparar":
        print(preparar(Path(args[1]).expanduser(), compilada))
        return
    if (len(args) < 3 or Path(args[-3]).name != "proton"
            or args[-2] not in ("waitforexitandrun", "run")
            or not re.fullmatch(r"ragnarok(?:[ _.-][^/]*)?\.exe", Path(args[-1]).name, re.I)):
        raise SystemExit("Use o atalho de Ragnarok.exe da Steam, sem argumentos extras após %command%.")
    antigo = Path(args[-3]).parent
    destino = preparar(antigo, compilada)
    args[-3] = str(destino / "proton")
    for nome in ("STEAM_COMPAT_TOOL_PATHS", "STEAM_COMPAT_MOUNTS"):
        if nome in os.environ:
            os.environ[nome] = ":".join(
                str(destino) if p == str(antigo) else p for p in os.environ[nome].split(":"))
    os.environ.update(PROTON_LOG="0", WINEDEBUG="-all")
    os.execvp(args[0], args)


if __name__ == "__main__":
    main(sys.argv[1:])
