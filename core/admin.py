from django.contrib import admin

from core.models import AuditLog, Organizacao, PerfilUsuario


@admin.register(Organizacao)
class OrganizacaoAdmin(admin.ModelAdmin):
    list_display = ("nome", "cnpj")


@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    list_display = ("usuario", "organizacao", "perfis")
    search_fields = ("usuario__username", "usuario__first_name", "usuario__last_name")


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    """Somente leitura: o log não se edita nem se apaga."""
    list_display = ("quando", "usuario", "tabela", "registro", "acao", "contrato_id")
    list_filter = ("tabela", "acao")
    search_fields = ("registro",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
