"""Eventograma do BM no modelo I9TMG: todas as medições lado a lado, por bloco de faturamento.

A mesma estrutura alimenta o Excel (exportacao.py) e a página de impressão/PDF.
"""
from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal

from contratos.models import ItemContrato
from dominio import calculos as calc
from medicoes import servicos
from medicoes.models import BM, BMItem

ZERO = Decimal("0")


@dataclass
class Coluna:
    bm: BM
    titulo: str
    competencia: str
    atual: bool


@dataclass
class Celula:
    evt: Decimal
    pct: Decimal  # fração (0,15 = 15%)
    valor: Decimal


@dataclass
class Linha:
    item: ItemContrato
    folha: bool
    unidade: str
    contratado_evt: Decimal  # 1 para itens em %, quantidade para itens por quantidade
    total: Decimal
    celulas: list
    observacao: str = ""

    @property
    def acumulado(self):
        evt = sum((c.evt for c in self.celulas), ZERO)
        valor = sum((c.valor for c in self.celulas), ZERO)
        return Celula(evt, (valor / self.total) if self.total else ZERO, valor)

    @property
    def saldo(self):
        a = self.acumulado
        valor = self.total - a.valor
        return Celula(self.contratado_evt - a.evt, (valor / self.total) if self.total else ZERO, valor)


@dataclass
class Bloco:
    numero: int
    bloco: object
    linhas: list
    total: Decimal
    medicao: list  # por coluna
    amortizacao: list
    retencao: list
    a_receber: list
    principal_nome: str = ""

    @property
    def medicao_total(self):
        return sum(self.medicao, ZERO)

    @property
    def total_adiantamento(self):
        return self.bloco.valor_adiantamento

    @property
    def total_retencao(self):
        return calc.percentual_de(self.total, self.bloco.pct_retencao)


@dataclass
class Eventograma:
    bm: BM
    contrato: object
    colunas: list
    blocos: list
    desconto_direto: list
    receber: list = field(default_factory=list)  # [(empresa, [por coluna])]
    empresa_principal: object = None

    @property
    def total_contrato(self):
        return sum((b.total for b in self.blocos), ZERO)

    def medicao_coluna(self, i):
        return sum((b.medicao[i] for b in self.blocos), ZERO)


def colunas_do_bm(bm):
    """BMs aprovados anteriores (a revisão válida de cada número) + o BM atual."""
    anteriores = {}
    for b in (BM.objects.filter(contrato=bm.contrato, numero__lt=bm.numero, status__in=BM.APROVADOS)
              .order_by("numero", "revisao")):
        anteriores[b.numero] = b
    lista = [anteriores[n] for n in sorted(anteriores)] + [bm]
    return [Coluna(b, b.historico or (f"Medição {b.numero:02d}" + (f" rev. {b.revisao}" if b.revisao else "")),
                   b.competencia.strftime("%m/%Y"), b.pk == bm.pk) for b in lista]


def _fechamento(b):
    if b.medicao_aprovada is not None:
        return servicos.fechamento_blocos(b)
    return servicos.fechamento_blocos(b, usar_aceito=False)


def montar(bm) -> Eventograma:
    contrato = bm.contrato
    revisao = bm.itens.select_related("item__revisao").first()
    revisao = revisao.item.revisao if revisao else contrato.revisao_vigente()
    colunas = colunas_do_bm(bm)
    itens = list(revisao.itens.order_by("ordem")) if revisao else []
    pais = {i.pai_id for i in itens if i.pai_id}
    blocos = servicos.blocos_do_contrato(contrato)
    principal = servicos.bloco_principal(blocos)

    medicoes = defaultdict(dict)  # item_id -> col -> BMItem
    for idx, col in enumerate(colunas):
        for bi in BMItem.objects.filter(bm=col.bm):
            medicoes[bi.item_id][idx] = bi
    obs_atual = {bi.item_id: bi.observacao for bi in BMItem.objects.filter(bm=bm)}

    def celula(item, bi):
        if bi is None:
            return Celula(ZERO, ZERO, ZERO)
        medida = bi.medida_aceita if bi.medida_aceita is not None else bi.medida_atual
        valor = bi.valor_aceito if bi.valor_aceito is not None else bi.valor_atual
        evt = medida / 100 if item.criterio == ItemContrato.Criterio.PERCENTUAL else medida
        return Celula(evt, (valor / item.valor) if item.valor else ZERO, valor)

    linhas_por_bloco = defaultdict(list)
    for it in itens:
        folha = it.pk not in pais
        bloco_id = it.bloco_id or (principal.pk if principal else None)
        pct = it.criterio == ItemContrato.Criterio.PERCENTUAL
        if folha:
            cels = [celula(it, medicoes[it.pk].get(i)) for i in range(len(colunas))]
            linha = Linha(it, True, "%" if pct else (it.unidade or "un"), Decimal("1") if pct else it.quantidade,
                          it.valor, cels, obs_atual.get(it.pk, ""))
        else:
            linha = Linha(it, False, "", ZERO, it.valor, [], "")
        linhas_por_bloco[bloco_id].append(linha)

    # pacotes mostram a soma dos seus itens
    folhas = [l for ls in linhas_por_bloco.values() for l in ls if l.folha]
    for ls in linhas_por_bloco.values():
        for l in ls:
            if l.folha:
                continue
            filhos = [f for f in folhas if f.item.codigo.startswith(l.item.codigo + ".")]
            l.total = sum((f.total for f in filhos), ZERO)
            l.celulas = []
            for i in range(len(colunas)):
                v = sum((f.celulas[i].valor for f in filhos), ZERO)
                l.celulas.append(Celula(ZERO, (v / l.total) if l.total else ZERO, v))

    nome_principal = ((principal.empresa.nome if principal.empresa else principal.nome) if principal else "")
    fechamentos = [{f.bloco.pk: f.resumo for f in _fechamento(c.bm)} for c in colunas]
    vazio = calc.ResumoBloco(ZERO, ZERO, ZERO)
    saida = []
    for n, b in enumerate(blocos, start=1):
        linhas = linhas_por_bloco.get(b.pk, [])
        total = sum((l.total for l in linhas if l.folha), ZERO)
        res = [f.get(b.pk, vazio) for f in fechamentos]
        saida.append(Bloco(n, b, linhas, total, [r.medicao for r in res], [r.amortizacao for r in res],
                           [r.retencao for r in res], [r.a_receber for r in res],
                           nome_principal))

    ev = Eventograma(bm, contrato, colunas, saida, [c.bm.desconto_direto for c in colunas],
                     empresa_principal=principal.empresa if principal else None)
    # quanto cada empresa recebe por coluna (mesma regra de servicos.a_receber_por_empresa)
    por_coluna = [dict(servicos.a_receber_por_empresa(c.bm, _fechamento(c.bm))) for c in colunas]
    nomes = []
    for d in por_coluna:
        nomes += [n for n in d if n not in nomes]
    ev.receber = [(nome, [d.get(nome, ZERO) for d in por_coluna]) for nome in nomes]
    return ev
