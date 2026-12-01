"""Indicadores do contrato e da carteira (resumo, dashboard e API)."""
from dataclasses import dataclass
from decimal import Decimal

from django.db.models import Sum

from contratos.models import ItemContrato
from dominio import calculos as calc


@dataclass
class Indicadores:
    vigente: Decimal
    vigente_proprio: Decimal
    vigente_direto: Decimal
    medido: Decimal
    residual_a_medir: Decimal
    pct_medido: Decimal
    liberado_liquido: Decimal
    amortizado: Decimal
    retido: Decimal
    adiantamento: Decimal
    bms_abertos: int
    bms_aguardando_cliente: int
    custo_orcado: Decimal
    resultado_orcado: Decimal
    margem_orcada: Decimal


def indicadores(contrato) -> Indicadores:
    from medicoes.models import BM, BMItem
    from medicoes.servicos import folhas

    revisao = contrato.revisao_vigente()
    itens = folhas(revisao) if revisao else []
    vigente = sum((i.valor for i in itens), Decimal("0")) or contrato.valor_bruto
    blocos_diretos = set(contrato.blocos.filter(tipo="direto").values_list("pk", flat=True))
    direto = sum((i.valor for i in itens if i.bloco_id in blocos_diretos
                  or i.vinculo_financeiro == ItemContrato.Vinculo.DIRETO), Decimal("0"))
    medido = (BMItem.objects.filter(bm__contrato=contrato, bm__status__in=BM.APROVADOS)
              .aggregate(t=Sum("valor_aceito"))["t"] or Decimal("0"))
    aprovados = contrato.bms.filter(status__in=BM.APROVADOS)
    agg = aprovados.aggregate(am=Sum("amortizacao"), ret=Sum("retencao"))
    liberado = contrato.bms.filter(status=BM.Status.LIBERADO).aggregate(t=Sum("liquido"))["t"] or Decimal("0")
    adiantamento = contrato.blocos.aggregate(t=Sum("valor_adiantamento"))["t"] or Decimal("0")
    proprio = vigente - direto
    resultado, margem = calc.margem(proprio, contrato.custo_orcado) if contrato.custo_orcado else (Decimal("0"), Decimal("0"))
    return Indicadores(
        vigente=calc.dinheiro(vigente), vigente_proprio=calc.dinheiro(proprio), vigente_direto=calc.dinheiro(direto),
        medido=calc.dinheiro(medido), residual_a_medir=calc.dinheiro(vigente - medido),
        pct_medido=(medido / vigente * 100) if vigente else Decimal("0"),
        liberado_liquido=calc.dinheiro(liberado), amortizado=calc.dinheiro(agg["am"] or 0),
        retido=calc.dinheiro(agg["ret"] or 0), adiantamento=calc.dinheiro(adiantamento),
        bms_abertos=contrato.bms.filter(status__in=BM.ABERTOS).count(),
        bms_aguardando_cliente=contrato.bms.filter(status=BM.Status.ENVIADO).count(),
        custo_orcado=contrato.custo_orcado, resultado_orcado=resultado, margem_orcada=margem)
