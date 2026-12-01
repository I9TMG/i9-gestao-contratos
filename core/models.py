"""Organização, perfis de acesso e log de auditoria."""
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db import models
from django.forms.models import model_to_dict

from core.middleware import usuario_atual


class Organizacao(models.Model):
    nome = models.CharField(max_length=200)
    cnpj = models.CharField(max_length=20, blank=True)

    class Meta:
        verbose_name = "organização"
        verbose_name_plural = "organizações"

    def __str__(self):
        return self.nome


class Perfil(models.TextChoices):
    DIRETORIA = "diretoria", "Diretoria"
    GESTOR = "gestor", "Gestor de contrato"
    PCP = "pcp", "PCP / Planejamento"
    OBRA = "obra", "Coordenação de obra"
    COMERCIAL = "comercial", "Comercial"
    SUPRIMENTOS = "suprimentos", "Suprimentos"
    FINANCEIRO = "financeiro", "Financeiro"


class PerfilUsuario(models.Model):
    """Uma pessoa pode ter mais de um perfil (hipótese H5)."""
    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="perfil")
    organizacao = models.ForeignKey(Organizacao, on_delete=models.PROTECT)
    perfis = models.JSONField(default=list, help_text="Lista de perfis: " + ", ".join(Perfil.values))

    class Meta:
        verbose_name = "perfil do usuário"
        verbose_name_plural = "perfis dos usuários"

    def __str__(self):
        nomes = [Perfil(p).label for p in self.perfis if p in Perfil.values]
        return f"{self.usuario} · {', '.join(nomes) or 'sem perfil'}"


def _serializar(instancia):
    dados = model_to_dict(instancia)
    for chave, valor in list(dados.items()):
        if isinstance(valor, Decimal):
            dados[chave] = str(valor)
        elif hasattr(valor, "isoformat"):
            dados[chave] = valor.isoformat()
        elif isinstance(valor, (list, tuple)) and valor and hasattr(valor[0], "pk"):
            dados[chave] = [v.pk for v in valor]
        elif isinstance(valor, (bytes, bytearray, memoryview)):
            dados[chave] = f"<arquivo de {len(bytes(valor))} bytes>"
    for campo in instancia._meta.concrete_fields:  # binários não editáveis ficam fora do model_to_dict
        if campo.get_internal_type() == "BinaryField" and campo.name not in dados:
            valor = getattr(instancia, campo.attname, None)
            dados[campo.name] = f"<arquivo de {len(bytes(valor))} bytes>" if valor else None
    return dados


class AuditLog(models.Model):
    """Registro imutável: só aceita inserção."""
    quando = models.DateTimeField(auto_now_add=True, db_index=True)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    tabela = models.CharField(max_length=80)
    registro = models.CharField(max_length=40)
    acao = models.CharField(max_length=20)  # criar, alterar, excluir
    antes = models.JSONField(null=True, blank=True)
    depois = models.JSONField(null=True, blank=True)
    contrato_id = models.BigIntegerField(null=True, blank=True, db_index=True)

    class Meta:
        ordering = ["-quando", "-id"]
        verbose_name = "registro de auditoria"
        verbose_name_plural = "auditoria"

    def save(self, *args, **kwargs):
        if self.pk:
            raise PermissionDenied("O log de auditoria não pode ser alterado.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionDenied("O log de auditoria não pode ser excluído.")

    def mudancas(self):
        antes, depois = self.antes or {}, self.depois or {}
        campos = sorted(set(antes) | set(depois))
        return [(c, antes.get(c), depois.get(c)) for c in campos if antes.get(c) != depois.get(c)]


class Auditado(models.Model):
    """Grava antes/depois no AuditLog a cada criação, alteração ou exclusão."""

    class Meta:
        abstract = True

    def contrato_auditoria(self):
        return getattr(self, "contrato_id", None)

    def save(self, *args, **kwargs):
        antes = None
        if self.pk:
            anterior = type(self).objects.filter(pk=self.pk).first()
            antes = _serializar(anterior) if anterior else None
        super().save(*args, **kwargs)
        depois = _serializar(self)
        if antes != depois:
            AuditLog.objects.create(
                usuario=usuario_atual(), tabela=self._meta.verbose_name, registro=str(self.pk),
                acao="alterar" if antes else "criar", antes=antes, depois=depois,
                contrato_id=self.contrato_auditoria())
        return self

    def delete(self, *args, **kwargs):
        antes = _serializar(self)
        contrato = self.contrato_auditoria()
        pk = self.pk
        resultado = super().delete(*args, **kwargs)
        AuditLog.objects.create(usuario=usuario_atual(), tabela=self._meta.verbose_name, registro=str(pk),
                                acao="excluir", antes=antes, depois=None, contrato_id=contrato)
        return resultado
