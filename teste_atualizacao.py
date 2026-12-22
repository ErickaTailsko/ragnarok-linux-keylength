"""Regressão: atualização da Steam entre duas aberturas, sem iniciar o jogo."""
import os
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main, mock

import iniciar as ro


class Atualizacao(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        env = mock.patch.dict(os.environ, HOME=str(self.home))
        env.start()
        self.addCleanup(env.stop)
        self.latest = self.home / "Proton Latest"
        self.latest.mkdir()
        pacote = mock.patch.object(ro, "PACOTE", self.home)
        pacote.start()
        self.addCleanup(pacote.stop)
        (self.home / "bin").mkdir()
        (self.home / "bin/bcrypt.dll").write_bytes(b"corrigida")
        original = sha256(b"original 11-14").hexdigest()
        corrigida = sha256(b"corrigida").hexdigest()
        tabela = mock.patch.dict(ro.VERSOES, {
            "11-14": ro.Versao(original, original, corrigida, "bcrypt")})
        tabela.start()
        self.addCleanup(tabela.stop)

    def instalar(self, versao):
        (self.latest / "version").write_text("1000 GE-Proton" + versao)
        (self.latest / "proton").write_text("versao " + versao)
        for arquivo in (ro.DLL, ro.SO):
            (self.latest / arquivo).parent.mkdir(parents=True, exist_ok=True)
            (self.latest / arquivo).write_bytes(("original " + versao).encode())

    def test_atualizacao_sem_trocar_bibliotecas(self):
        self.instalar("11-14")
        copia = ro.preparar(self.latest)
        self.instalar("99-99")
        self.assertEqual(ro.preparar(self.latest), copia)
        self.assertEqual((copia / ro.DLL).read_bytes(), b"corrigida")
        self.assertEqual((self.latest / ro.DLL).read_bytes(), b"original 99-99")
        self.assertEqual((copia / "proton").read_text(), "versao 11-14")

    def test_copia_adulterada(self):
        self.instalar("11-14")
        copia = ro.preparar(self.latest)
        (copia / ro.DLL).unlink()
        (copia / ro.DLL).write_bytes(b"alterado")
        with self.assertRaises(SystemExit):
            ro.preparar(self.latest)

    def test_backend_alterado(self):
        self.instalar("11-14")
        copia = ro.preparar(self.latest)
        (copia / ro.SO).write_bytes(b"alterado")
        with self.assertRaises(SystemExit):
            ro.preparar(self.latest)

    def test_migracao_v1(self):
        self.instalar("11-14")
        copia = ro.preparar(self.latest)
        (copia.parent / "ativa").unlink()
        self.instalar("11-19")
        self.assertEqual(ro.preparar(self.latest), copia)
        self.assertEqual((copia.parent / "ativa").read_text().strip(), "11-14")

    def test_sem_versao_compativel(self):
        self.instalar("99-99")
        with self.assertRaises(SystemExit):
            ro.preparar(self.latest)
        self.assertEqual((self.latest / ro.DLL).read_bytes(), b"original 99-99")


if __name__ == "__main__":
    main()
