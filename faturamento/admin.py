from django.contrib import admin

from faturamento.models import Lancamento


@admin.register(Lancamento)
class LancamentoAdmin(admin.ModelAdmin):
    list_display = ("contrato", "competencia", "tipo", "descricao", "valor_nf", "descontos", "numero_nf", "bm")
    list_filter = ("tipo", "contrato")
    search_fields = ("descricao", "numero_nf", "contrato__codigo")
