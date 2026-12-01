"""Previsão de faturamento e recebimento.

Cada valor carrega a sua origem, para separar o que é firme do que é estimativa:
  faturado        NF emitida (lançamento do tipo faturado)
  bm_aprovado     BM aprovado/liberado ainda sem NF lançada — firme, vira NF
  bm_em_aprovacao BM em rascunho, revisão interna ou com o cliente — provável
  projecao        projeção lançada à mão (estimativa)
Projeção de um mês em que o contrato já tem BM aberto ou aprovado é marcada como substituída e não soma.
"""
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from django.conf import settings

from dominio import calculos as calc
from faturamento.models import Lancamento
from medicoes import servicos as bm_servicos
from medicoes.models import BM

ZERO = Decimal("0")
ORIGENS = [
    ("faturado", "Faturado (NF emitida)"),
    ("bm_aprovado", "BM aprovado, NF a emitir"),
    ("bm_em_aprovacao", "BM em aprovação"),
    ("projecao", "Projeção"),
]
FIRMES = {"faturado", "bm_aprovado"}
ROTULO = dict(ORIGENS) | {"projecao_substituida": "Projeção substituída pelo BM"}


def dia_nf():
    return int(getattr(settings, "DIA_NF_PADRAO", 25))


def mes(d: date) -> date:
    return d.replace(day=1)


def somar_meses(d: date, n: int) -> date:
    a, m = divmod(d.month - 1 + n, 12)
    return date(d.year + a, m + 1, 1)


@dataclass
class Linha:
    contrato: object
    origem: str
    competencia: date
    descricao: str
    faturamento: Decimal
    recebimento: Decimal
    data_recebimento: date
    ref: object = None  # Lancamento ou BM
    recebido: bool = False

    @property
    def rotulo(self):
        return ROTULO[self.origem]

    @property
    def firme(self):
        return self.origem in FIRMES

    @property
    def soma(self):
        return self.origem != "projecao_substituida"


def _prazo(contrato):
    cond = getattr(contrato, "condicoes", None)
    return (cond.prazo_dias if cond else 30), (cond.dias_pagamento if cond else [])


def data_recebimento(contrato, competencia, data_nf=None):
    prazo, dias = _prazo(contrato)
    base = data_nf or competencia.replace(day=min(dia_nf(), 28))
    return calc.vencimento(base, prazo, dias)


def linhas_do_contrato(contrato):
    linhas = []
    bms = list(contrato.bms.exclude(status__in=(BM.Status.DEVOLVIDO, BM.Status.ESTORNADO)))
    meses_com_bm = {mes(b.competencia) for b in bms}
    faturados_bm = set(contrato.lancamentos.filter(tipo=Lancamento.Tipo.FATURADO)
                       .exclude(bm=None).values_list("bm_id", flat=True))
    for l in contrato.lancamentos.select_related("bm"):
        receber = calc.dinheiro(l.valor_receber)
        quando = l.recebido_em or l.data_recebimento or data_recebimento(contrato, l.competencia, l.data_nf)
        if l.tipo == Lancamento.Tipo.FATURADO:
            origem = "faturado"
        else:
            origem = "projecao_substituida" if mes(l.competencia) in meses_com_bm else "projecao"
        linhas.append(Linha(contrato, origem, mes(l.competencia), l.descricao, calc.dinheiro(l.valor_nf), receber,
                            quando, l, bool(l.recebido_em)))
    for b in bms:
        if b.pk in faturados_bm:
            continue
        if b.status in BM.APROVADOS:
            origem, valor = "bm_aprovado", b.liquido or ZERO
        else:
            origem, valor = "bm_em_aprovacao", bm_servicos.resumo_financeiro(b).liquido
        linhas.append(Linha(contrato, origem, mes(b.competencia), f"{b.rotulo} · {b.get_status_display().lower()}",
                            calc.dinheiro(valor), calc.dinheiro(valor), data_recebimento(contrato, mes(b.competencia)), b))
    return sorted(linhas, key=lambda x: (x.competencia, x.origem))


@dataclass
class Previsao:
    meses: list
    linhas_contrato: list  # [(contrato, {mes|"antes"|"depois": [Linha]})]
    totais: dict  # origem -> {chave: valor}
    visao: str

    def chaves(self):
        return ["antes"] + self.meses + ["depois"]


def montar(contratos, inicio: date, n_meses: int = 7, visao: str = "faturamento") -> Previsao:
    meses = [somar_meses(mes(inicio), i) for i in range(n_meses)]
    primeiro, ultimo = meses[0], meses[-1]

    def chave(linha):
        d = linha.competencia if visao == "faturamento" else mes(linha.data_recebimento)
        return "antes" if d < primeiro else "depois" if d > ultimo else d

    tabela, totais = [], defaultdict(lambda: defaultdict(lambda: ZERO))
    for c in contratos:
        celulas = defaultdict(list)
        for ln in linhas_do_contrato(c):
            k = chave(ln)
            celulas[k].append(ln)
            if ln.soma:
                totais[ln.origem][k] += ln.faturamento if visao == "faturamento" else ln.recebimento
        tabela.append((c, celulas))
    return Previsao(meses, tabela, totais, visao)


def valor(linhas, visao):
    return sum((l.faturamento if visao == "faturamento" else l.recebimento for l in linhas if l.soma), ZERO)
