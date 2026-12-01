from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from contratos.indicadores import indicadores
from core.permissoes import contratos_visiveis, pode
from dominio import calculos as calc
from medicoes.models import BM


@login_required
def dashboard(request):
    contratos = list(contratos_visiveis(request.user).select_related("cliente").exclude(status="encerrado"))
    linhas = [(c, indicadores(c)) for c in contratos]
    ver_margem = pode(request.user, "ver_margem")
    tot = {
        "vigente": sum((i.vigente for _, i in linhas), Decimal("0")),
        "medido": sum((i.medido for _, i in linhas), Decimal("0")),
        "residual": sum((i.residual_a_medir for _, i in linhas), Decimal("0")),
        "liberado": sum((i.liberado_liquido for _, i in linhas), Decimal("0")),
    }
    if ver_margem:
        pares = [(i.vigente_proprio, i.custo_orcado) for _, i in linhas if i.custo_orcado]
        tot["margem"] = calc.margem_carteira(pares) if pares else None
    ids = [c.pk for c in contratos]
    bms = BM.objects.filter(contrato_id__in=ids).select_related("contrato")
    fila = {
        "rascunho": bms.filter(status=BM.Status.RASCUNHO).count(),
        "revisao": bms.filter(status=BM.Status.REVISAO).count(),
        "enviado": bms.filter(status=BM.Status.ENVIADO).count(),
        "liberar": bms.filter(status__in=(BM.Status.APROVADO, BM.Status.PARCIAL)).count(),
    }
    recentes = bms.order_by("-id")[:6]
    return render(request, "core/dashboard.html", {
        "linhas": linhas, "tot": tot, "fila": fila, "recentes": recentes, "ver_margem": ver_margem})
