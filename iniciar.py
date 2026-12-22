"""Use no atalho do Ragnarok da Steam: python3 "/caminho/iniciar.py" %command%"""
from pathlib import Path
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from typing import NamedTuple

DLL = Path("files/lib/wine/i386-windows/bcrypt.dll")
SO = Path("files/lib/wine/i386-unix/bcrypt.so")
PACOTE = Path(__file__).resolve().parent


class Versao(NamedTuple):
    original: str
    backend: str
    corrigida: str
    binario: str


VERSOES = {
    "11-14": Versao(
        "885c0099136e4ce245728c8d943e6d096e2e6edc0365f2d8fb92c6b703d04061",
        "aa21d596ed24acce738dc7d56752292c91ba53bf330d02bc944d8432b9a5209b",
        "44e5350f412184a65a1d062f769cabfdb4c711b9bd6c979543010465892a0b17",
        "bcrypt"),
    "11-19": Versao(
        "4180033e21a8682c69c3c88e26ab5e6e50513eb59af88c4bf3f940d64329b660",
        "aa21d596ed24acce738dc7d56752292c91ba53bf330d02bc944d8432b9a5209b",
        "cb9951c434fde01f4fb586cabbf7192c642cce7a15e714c18235fb867940d882",
        "bcrypt-11-19"),
}


def conferir(arquivo, esperado):
    if not arquivo.is_file() or hashlib.sha256(arquivo.read_bytes()).hexdigest() != esperado:
        raise SystemExit(f"Arquivo ausente ou versão incompatível: {arquivo}")


def identificar(pasta):
    arquivo = pasta / "version"
    campos = arquivo.read_text().split() if arquivo.is_file() else []
    return campos[-1].removeprefix("GE-Proton") if campos and campos[-1].startswith("GE-Proton") else ""


def preparar(origem, compilada=False, versao=None):
    if os.geteuid() == 0:
        raise SystemExit("Execute sem sudo.")
    origem = origem.resolve()
    base = Path.home() / ".local/share/ro-keylength"
    base.mkdir(parents=True, mode=0o700, exist_ok=True)
    ativa = base / ("ativa-compilada" if compilada else "ativa")
    automatico = versao is None
    if automatico:
        if ativa.is_file():
            versao = ativa.read_text().strip()
        elif not compilada and (base / "GE-Proton11-14-v1").is_dir():
            versao = "11-14"  # instalações da primeira versão
        else:
            versao = identificar(origem)
    if versao not in VERSOES:
        raise SystemExit("Sem cópia compatível. Versões aceitas: " + ", ".join(VERSOES))
    receita = VERSOES[versao]
    if compilada:
        nova = PACOTE / "fontes" / (receita.binario + "-compilada.dll")
        if not nova.is_file():
            raise SystemExit(f"Execute bash fontes/compilar.sh {versao} antes de usar --compilada.")
        digest = hashlib.sha256(nova.read_bytes()).hexdigest()
    else:
        nova = PACOTE / "bin" / (receita.binario + ".dll")
        digest = receita.corrigida
    destino = base / (f"GE-Proton{versao}-" + (digest[:16] if compilada else "v1"))
    if not destino.exists():
        if not (origem / "proton").is_file() or identificar(origem) != versao:
            raise SystemExit(f"Para criar esta cópia, selecione o GE-Proton{versao} original.")
        conferir(origem / DLL, receita.original)
        conferir(origem / SO, receita.backend)
        conferir(nova, digest)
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
            try:
                copia.rename(destino)
            except OSError:
                if not destino.is_dir():
                    raise
    if destino.is_symlink() or identificar(destino) != versao:
        raise SystemExit("Versão inesperada na cópia privada do Proton.")
    conferir(destino / DLL, digest)
    conferir(destino / SO, receita.backend)
    if not (destino / "proton").is_file():
        raise SystemExit("Cópia incompleta do Proton.")
    if automatico and not ativa.exists():
        with tempfile.NamedTemporaryFile(dir=base, mode="w", delete=False) as f:
            f.write(versao + "\n")
        os.replace(f.name, ativa)
    return destino


def main(args):
    compilada = args[:1] == ["--compilada"]
    if compilada:
        args = args[1:]
    versao = None
    if len(args) >= 2 and args[0] == "--versao":
        versao = args[1]
        args = args[2:]
    if len(args) == 2 and args[0] == "--preparar":
        print(preparar(Path(args[1]).expanduser(), compilada, versao))
        return
    if (len(args) < 3 or Path(args[-3]).name != "proton"
            or args[-2] not in ("waitforexitandrun", "run")
            or not re.fullmatch(r"ragnarok(?:[ _.-][^/]*)?\.exe", Path(args[-1]).name, re.I)):
        raise SystemExit("Use o atalho de Ragnarok.exe da Steam, sem argumentos extras após %command%.")
    antigo = Path(args[-3]).parent
    destino = preparar(antigo, compilada, versao)
    args[-3] = str(destino / "proton")
    for nome in ("STEAM_COMPAT_TOOL_PATHS", "STEAM_COMPAT_MOUNTS"):
        if nome in os.environ:
            os.environ[nome] = ":".join(
                str(destino) if p == str(antigo) else p for p in os.environ[nome].split(":"))
    os.environ.update(PROTON_LOG="0", WINEDEBUG="-all")
    os.execvp(args[0], args)


if __name__ == "__main__":
    main(sys.argv[1:])
