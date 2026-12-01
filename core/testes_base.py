"""Montagem comum dos testes: organização, usuários por perfil e um contrato com EAP fictícia."""
from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User

from contratos import importacao
from contratos.models import BlocoFaturamento, Cliente, CondicaoComercial, Contrato, ContratoMembro, EmpresaFaturadora
from core.models import Organizacao, PerfilUsuario

EAP = [
    ["1", "ENGENHARIA", "", "", "", 400000, "", ""],
    ["1.1", "Projeto", "vb", 1, 300000, 300000, "%", ""],
    ["1.2", "Data book", "vb", 1, 100000, 100000, "%", ""],
    ["2", "FABRICAÇÃO", "", "", "", 1000000, "", ""],
    ["2.1", "Estrutura", "kg", 10000, 100, 1000000, "quantidade", ""],
    ["3", "EQUIPAMENTOS FATURAMENTO DIRETO", "", "", "", 600000, "", ""],
    ["3.1", "Motores", "un", 3, 200000, 600000, "quantidade", ""],
]
MAPA = {"codigo": 0, "descricao": 1, "unidade": 2, "quantidade": 3, "preco_unitario": 4, "valor": 5,
        "criterio": 6, "vinculo": 7}
TOTAL = Decimal("2000000.00")


def usuario(org, login, perfis, superuser=False):
    u = User.objects.create_user(login, password="x", is_superuser=superuser, is_staff=superuser)
    PerfilUsuario.objects.create(usuario=u, organizacao=org, perfis=perfis)
    return u


def montar(testcase, adiantamento=Decimal("500000"), amortizacao=Decimal("25"), retencao=Decimal("5")):
    t = testcase
    t.org = Organizacao.objects.create(nome="Org Teste")
    t.diretoria = usuario(t.org, "diretoria", ["diretoria"])
    t.gestor = usuario(t.org, "gestor", ["gestor"])
    t.pcp = usuario(t.org, "pcp", ["pcp"])
    t.obra = usuario(t.org, "obra", ["obra"])
    t.financeiro = usuario(t.org, "financeiro", ["financeiro"])
    t.intruso = usuario(t.org, "intruso", ["gestor"])  # gestor de outro contrato
    cliente = Cliente.objects.create(organizacao=t.org, razao_social="Cliente Teste")
    t.contrato = Contrato.objects.create(organizacao=t.org, cliente=cliente, codigo="T-1", titulo="Contrato teste",
                                         valor_bruto=TOTAL, custo_orcado=Decimal("1200000"),
                                         status=Contrato.Status.VIGENTE)
    CondicaoComercial.objects.create(contrato=t.contrato, prazo_dias=15, dias_pagamento=[1, 3], confirmada=True)
    t.empresa = EmpresaFaturadora.objects.create(organizacao=t.org, nome="Empresa A")
    t.empresa_b = EmpresaFaturadora.objects.create(organizacao=t.org, nome="Empresa B")
    t.bloco = BlocoFaturamento.objects.create(contrato=t.contrato, ordem=1, nome="Empresa A", empresa=t.empresa,
                                              valor_adiantamento=adiantamento, pct_amortizacao=amortizacao,
                                              pct_retencao=retencao)
    # faturamento direto com as mesmas taxas, amortizando do adiantamento principal (caso Josapar)
    t.bloco_fd = BlocoFaturamento.objects.create(contrato=t.contrato, ordem=3, nome="Faturamento direto",
                                                 tipo="direto", pct_amortizacao=amortizacao, pct_retencao=retencao)
    for u in (t.gestor, t.pcp, t.obra, t.financeiro):
        ContratoMembro.objects.create(contrato=t.contrato, usuario=u)
    t.outro = Contrato.objects.create(organizacao=t.org, cliente=cliente, codigo="T-2", titulo="Outro",
                                      valor_bruto=Decimal("1000"), status=Contrato.Status.VIGENTE)
    ContratoMembro.objects.create(contrato=t.outro, usuario=t.intruso)
    previa = importacao.analisar([list(l) for l in EAP], MAPA, TOTAL)
    assert not previa.erros, previa.erros
    importacao.gravar(t.contrato, previa, "")
    t.itens = {i.codigo: i for i in t.contrato.itens_vigentes()}
    t.competencia = date(2026, 10, 1)
