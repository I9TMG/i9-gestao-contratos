"""Importação da EAP, isolamento por contrato (T14) e margem oculta (T15)."""
from decimal import Decimal
from io import BytesIO

from django.test import TestCase
from openpyxl import Workbook

from contratos import importacao
from contratos.models import Contrato
from core.testes_base import EAP, MAPA, montar
from dominio.calculos import RegraViolada
from medicoes import servicos

D = Decimal


class ImportacaoEAP(TestCase):
    def setUp(self):
        montar(self)

    def test_hierarquia_valor_do_pacote_e_heranca_do_faturamento_direto(self):
        pacote = self.contrato.itens_vigentes().get(codigo="3")
        self.assertEqual(pacote.valor, D("600000.00"))
        self.assertEqual(self.itens["3.1"].pai, pacote)
        self.assertEqual(self.itens["3.1"].vinculo_financeiro, "direto")
        self.assertEqual(self.itens["2.1"].criterio, "quantidade")
        self.assertEqual(self.itens["1.1"].criterio, "percentual")

    def test_codigo_duplicado_e_pacote_ausente_sao_erros(self):
        linhas = [list(l) for l in EAP] + [["2.1", "Repetido", "kg", 1, 1, 1, "", ""], ["9.1", "Órfão", "vb", 1, 1, 1, "", ""]]
        p = importacao.analisar(linhas, MAPA, D("2000002"))
        self.assertTrue(any("repetido" in e for e in p.erros))
        self.assertTrue(any("sem o pacote 9" in e for e in p.erros))
        with self.assertRaises(RegraViolada):
            importacao.gravar(self.outro, p, "x")

    def test_diferenca_para_o_comercial_exige_justificativa(self):
        p = importacao.analisar([list(l) for l in EAP], MAPA, D("2100000"))
        self.assertEqual(p.diferenca, D("-100000.00"))
        with self.assertRaises(RegraViolada):
            importacao.gravar(self.outro, p, "  ")
        rev = importacao.gravar(self.outro, p, "Desconto comercial de 100 mil no fechamento")
        self.assertEqual(rev.diferenca_comercial, D("-100000.00"))

    def test_reimportar_com_bm_e_bloqueado(self):
        servicos.criar_bm(self.contrato, self.competencia, self.pcp)
        p = importacao.analisar([list(l) for l in EAP], MAPA, D("2000000"))
        with self.assertRaises(RegraViolada):
            importacao.gravar(self.contrato, p, "")

    def test_leitura_de_planilha_com_cabecalho_deslocado(self):
        wb = Workbook()
        ws = wb.active
        ws.append(["Proposta 123 — planilha de preços"])
        ws.append([])
        ws.append(["Item", "Descrição", "Un", "Qtde", "Valor unitário (R$)", "Valor total (R$)"])
        ws.append(["1", "Pacote", "", None, None, 100])
        ws.append(["1.1", "Serviço", "vb", 1, 100, 100])
        buf = BytesIO()
        wb.save(buf)
        buf.seek(0)
        cab, linhas = importacao.ler_planilha(buf)
        mapa = importacao.mapear_auto(cab)
        self.assertEqual((mapa["codigo"], mapa["descricao"], mapa["valor"], mapa["preco_unitario"]), (0, 1, 5, 4))
        p = importacao.analisar(linhas, mapa, D("100"))
        self.assertEqual((p.erros, p.total_itens), ([], D("100.00")))

    def test_fluxo_de_tela_upload_previa_confirmacao(self):
        wb = Workbook()
        ws = wb.active
        ws.append(["Código", "Descrição", "Valor total"])
        ws.append(["1", "Serviço único", 1000])
        buf = BytesIO()
        wb.save(buf)
        buf.seek(0)
        buf.name = "itens.xlsx"
        self.client.force_login(self.intruso)  # gestor do contrato T-2
        r = self.client.post(f"/contratos/{self.outro.pk}/importar-eap/", {"arquivo": buf})
        self.assertRedirects(r, f"/contratos/{self.outro.pk}/importar-eap/previa/")
        r = self.client.get(r.url)
        self.assertContains(r, "Serviço único")
        r = self.client.post(f"/contratos/{self.outro.pk}/importar-eap/previa/",
                             {"col_codigo": "0", "col_descricao": "1", "col_valor": "2", "acao": "confirmar"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.outro.itens_vigentes().count(), 1)


class Acesso(TestCase):
    def setUp(self):
        montar(self)

    def test_t14_isolamento_por_contrato(self):
        self.client.force_login(self.intruso)
        self.assertEqual(self.client.get(f"/contratos/{self.contrato.pk}/").status_code, 404)
        self.assertEqual(self.client.get(f"/contratos/{self.contrato.pk}/api/resumo/").status_code, 404)
        self.assertNotContains(self.client.get("/contratos/"), "T-1")
        self.client.force_login(self.diretoria)
        self.assertEqual(self.client.get(f"/contratos/{self.contrato.pk}/").status_code, 200)

    def test_t15_margem_oculta_para_financeiro(self):
        self.client.force_login(self.financeiro)
        dados = self.client.get(f"/contratos/{self.contrato.pk}/api/resumo/").json()
        self.assertNotIn("margem_orcada", dados)
        self.assertNotIn("custo_orcado", dados)
        self.assertNotContains(self.client.get(f"/contratos/{self.contrato.pk}/"), "Margem orçada")
        self.assertNotContains(self.client.get("/"), "Margem orçada")
        self.client.force_login(self.gestor)
        dados = self.client.get(f"/contratos/{self.contrato.pk}/api/resumo/").json()
        self.assertEqual(dados["margem_orcada"], "14.3")  # (1.400.000 próprio − 1.200.000) ÷ 1.400.000

    def test_importacao_exige_perfil(self):
        self.client.force_login(self.pcp)
        self.assertEqual(self.client.get(f"/contratos/{self.contrato.pk}/importar-eap/").status_code, 403)

    def test_anonimo_vai_para_login(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/entrar/", r.url)

    def test_condicoes_ocultas_para_obra(self):
        self.client.force_login(self.obra)
        r = self.client.get(f"/contratos/{self.contrato.pk}/")
        self.assertNotContains(r, "dias após a NF")
        self.assertEqual(Contrato.objects.count(), 2)


class ConfigurarFaturamento(TestCase):
    def setUp(self):
        montar(self)

    def test_cadastrar_empresa_bloco_e_mover_pacote(self):
        self.client.force_login(self.gestor)
        url = f"/contratos/{self.contrato.pk}/faturamento/"
        r = self.client.post(url, {"nova_empresa": "Empresa C", "local": "Paranaguá/PR"})
        self.assertEqual(r.status_code, 302)
        from contratos.models import EmpresaFaturadora
        c = EmpresaFaturadora.objects.get(nome="Empresa C")
        r = self.client.post(url, {"novo_bloco": "Empresa C", "novo_tipo": "proprio", "novo_empresa": str(c.pk)})
        bloco_c = self.contrato.blocos.get(nome="Empresa C")
        pacote2 = self.contrato.itens_vigentes().get(codigo="2")
        dados = {"pacote_%d" % pacote2.pk: str(bloco_c.pk),
                 f"b{self.bloco.pk}_nome": "Empresa A", f"b{self.bloco.pk}_tipo": "proprio",
                 f"b{self.bloco.pk}_empresa": str(self.empresa.pk), f"b{self.bloco.pk}_adiantamento": "500.000,00",
                 f"b{self.bloco.pk}_amortizacao": "25", f"b{self.bloco.pk}_retencao": "5"}
        self.client.post(url, dados)
        self.assertEqual(self.contrato.itens_vigentes().get(codigo="2.1").bloco, bloco_c)
        self.bloco.refresh_from_db()
        self.assertEqual(self.bloco.valor_adiantamento, D("500000.00"))
        self.contrato.refresh_from_db()
        self.assertEqual(self.contrato.local, "Paranaguá/PR")

    def test_financeiro_nao_configura(self):
        self.client.force_login(self.financeiro)
        r = self.client.post(f"/contratos/{self.contrato.pk}/faturamento/", {"nova_empresa": "X"})
        self.assertEqual(r.status_code, 403)
