"""Trilha de auditoria: só inserção, com antes e depois."""
from django.core.exceptions import PermissionDenied
from django.test import TestCase

from core.middleware import _local
from core.models import AuditLog
from core.testes_base import montar
from medicoes import servicos


class Auditoria(TestCase):
    def setUp(self):
        montar(self)

    def test_log_nao_pode_ser_alterado_nem_apagado(self):
        log = AuditLog.objects.first()
        log.acao = "adulterado"
        with self.assertRaises(PermissionDenied):
            log.save()
        with self.assertRaises(PermissionDenied):
            log.delete()

    def test_alteracao_grava_antes_e_depois_com_usuario(self):
        _local.usuario = self.pcp
        try:
            bm = servicos.criar_bm(self.contrato, self.competencia, self.pcp)
            servicos.salvar_avanco(bm, {self.itens["1.1"].pk: 25}, self.pcp)
        finally:
            _local.usuario = None
        log = AuditLog.objects.filter(tabela="item do BM", acao="alterar").latest("id")
        self.assertEqual(log.usuario, self.pcp)
        self.assertEqual(log.contrato_id, self.contrato.pk)
        mudancas = {c: (a, d) for c, a, d in log.mudancas()}
        self.assertEqual(mudancas["medida_atual"], ("0.0000", "25.0000"))
