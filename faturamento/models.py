"""Lançamentos de faturamento: NFs emitidas (faturado) e projeções.

BMs aprovados e em aprovação não são lançados aqui: a previsão os lê direto do BM. Quando a NF de um BM
é lançada (campo bm), o BM sai da previsão e passa a contar como faturado — nada é contado duas vezes.
"""
from django.db import models

from contratos.models import DINHEIRO, BlocoFaturamento, Contrato
from core.models import Auditado


class Lancamento(Auditado):
    class Tipo(models.TextChoices):
        FATURADO = "faturado", "Faturado (NF emitida)"
        PROJECAO = "projecao", "Projeção"

    contrato = models.ForeignKey(Contrato, on_delete=models.PROTECT, related_name="lancamentos")
    tipo = models.CharField(max_length=10, choices=Tipo.choices, default=Tipo.PROJECAO)
    competencia = models.DateField("competência", help_text="Mês do faturamento (dia 1).")
    descricao = models.CharField("descrição", max_length=200)
    valor_nf = models.DecimalField("valor da NF / faturamento (R$)", default=0, **DINHEIRO)
    descontos = models.DecimalField("descontos no recebimento (R$)", default=0, **DINHEIRO,
                                    help_text="Adiantamento, retenção ou outros descontados no pagamento. "
                                              "Negativo = valor a mais no recebimento (ex.: liberação de retenção).")
    obs_descontos = models.CharField("motivo dos descontos", max_length=200, blank=True)
    bloco = models.ForeignKey(BlocoFaturamento, null=True, blank=True, on_delete=models.PROTECT,
                              related_name="lancamentos", verbose_name="empresa (bloco)")
    bm = models.ForeignKey("medicoes.BM", null=True, blank=True, on_delete=models.PROTECT,
                           related_name="lancamentos", verbose_name="BM faturado nesta NF")
    numero_nf = models.CharField("nº da NF", max_length=30, blank=True)
    data_nf = models.DateField("data da NF", null=True, blank=True)
    data_recebimento = models.DateField("recebimento previsto", null=True, blank=True,
                                        help_text="Vazio: calculado pela condição de pagamento.")
    recebido_em = models.DateField("recebido em", null=True, blank=True)

    class Meta:
        verbose_name = "lançamento de faturamento"
        verbose_name_plural = "lançamentos de faturamento"
        ordering = ["contrato", "competencia", "id"]

    def __str__(self):
        return f"{self.contrato.codigo} · {self.competencia:%m/%Y} · {self.descricao}"

    @property
    def valor_receber(self):
        return self.valor_nf - self.descontos
