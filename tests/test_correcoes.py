"""Testes de regressao: trava de aprovacao, texto na tela, roteiro, busca e storyboard."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "automacao"))

import gate  # noqa: E402
import orquestrador  # noqa: E402
import pesquisa_web  # noqa: E402
import pipeline_s2  # noqa: E402

ROTEIRO = {"titulo": "Teste", "slides": [{"titulo": "Salário", "texto": "R$ 1.500 até março."},
                                         {"titulo": "Fim", "texto": "Veja na página."}]}


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.projeto = Path(tmp.name)
        (self.projeto / "saidas").mkdir()

    def escrever(self, rel, texto):
        (self.projeto / rel).write_text(texto, encoding="utf-8")


class Trava(Base):
    def test_status(self):
        for texto in ("NÃO APROVADO", "Ainda não pode ser aprovado", "- Status: APROVADO | REPROVADO",
                      "- Status: REPROVADO", "Status: APROVADO\nStatus: REPROVADO", ""):
            self.assertNotEqual(gate.status_revisao(texto), "APROVADO", texto)
        for texto in ("APROVADO", "- Status: APROVADO", "**Status:** APROVADO",
                      "## Status\n- APROVADO\n\nNenhum item REPROVADO."):
            self.assertEqual(gate.status_revisao(texto), "APROVADO", texto)

    def test_aprovacao_vale_so_para_o_conteudo_revisado(self):
        self.escrever("aprovacao.md", "- Status: APROVADO\n")
        self.escrever("saidas/roteiro.json", json.dumps(ROTEIRO))
        with self.assertRaises(SystemExit):
            gate.verificar(self.projeto)  # sem carimbo
        gate.carimbar(self.projeto)
        gate.verificar(self.projeto)
        self.escrever("saidas/roteiro.json", "{}")
        with self.assertRaises(SystemExit):
            gate.verificar(self.projeto)

    def test_nao_carimba_reprovado(self):
        self.escrever("aprovacao.md", "NÃO APROVADO")
        with self.assertRaises(SystemExit):
            gate.carimbar(self.projeto)

    def test_video_escolhido(self):
        self.escrever("saidas/video-animado.mp4", "a")
        self.assertEqual(gate.escolher_video(self.projeto).name, "video-animado.mp4")
        self.escrever("saidas/video-com-voz.mp4", "b")
        self.assertEqual(gate.escolher_video(self.projeto).name, "video-com-voz.mp4")
        os.utime(self.projeto / "saidas/video-com-voz.mp4", (1, 1))
        with self.assertRaises(SystemExit):
            gate.escolher_video(self.projeto)  # voz mais antiga que o render


class Texto(unittest.TestCase):
    def test_preserva_acentos_e_simbolos(self):
        self.assertEqual(pipeline_s2.clean_text("Salário sobe 7,5% para R$ 1.500", 60),
                         "SALÁRIO SOBE 7,5% PARA R$ 1.500")

    def test_conserta_mojibake(self):
        self.assertEqual(pipeline_s2.clean_text("informaÃ§Ã£o", 60), "INFORMAÇÃO")


class Roteiro(unittest.TestCase):
    def test_extrai_bloco_json(self):
        texto = "## Roteiro\n{nota}\n```json\n" + json.dumps(ROTEIRO) + "\n```\n"
        self.assertEqual(orquestrador.extrair_roteiro(texto)["titulo"], "Teste")

    def test_rejeita_sem_json_ou_sem_slides(self):
        for texto in ("so markdown", '{"titulo": "x"}', "{quebrado", '{"slides": []}'):
            with self.assertRaises(SystemExit):
                orquestrador.extrair_roteiro(texto)


class Busca(unittest.TestCase):
    def test_nao_corta_resposta_openai(self):
        longo = "x" * 900 + " https://exemplo.gov.br/fonte"
        saida = pesquisa_web.formatar([{"titulo": "t", "url": "", "snippet": longo,
                                        "fonte": "openai_web_search"}], "openai_web_search")
        self.assertIn("https://exemplo.gov.br/fonte", saida)


class Storyboard(Base):
    def gerar(self, roteiro, **kw):
        return pipeline_s2.build_artifacts(self.projeto, "p", roteiro, style="cartoon", **kw)[0]

    def test_regera_quando_roteiro_muda(self):
        (self.projeto / "animacao").mkdir()
        self.gerar(ROTEIRO)
        novo = dict(ROTEIRO, slides=[{"titulo": "Outro", "texto": "Novo."}])
        self.assertEqual(len(self.gerar(novo)["cenas"]), 1)

    def test_final_bloqueia_roteiro_alterado(self):
        (self.projeto / "animacao").mkdir()
        self.gerar(ROTEIRO)
        with self.assertRaises(SystemExit):
            self.gerar(dict(ROTEIRO, titulo="Mudou"), final=True)

    def test_recusa_roteiro_de_exemplo(self):
        modelo = json.loads((ROOT / "projetos/_modelo/saidas/roteiro.json").read_text(encoding="utf-8-sig"))
        with self.assertRaises(SystemExit):
            self.gerar(modelo)


if __name__ == "__main__":
    unittest.main()
