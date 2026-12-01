from django.contrib import admin

from medicoes.models import BM, BMEvento, BMItem


class BMEventoInline(admin.TabularInline):
    model = BMEvento
    extra = 0
    readonly_fields = ("de_status", "para_status", "usuario", "quando", "comentario")
    can_delete = False


@admin.register(BM)
class BMAdmin(admin.ModelAdmin):
    """Consulta. Mudanças de status só pelo fluxo do app, para valer as regras."""
    list_display = ("__str__", "competencia", "status", "medicao_aprovada", "liquido")
    list_filter = ("status", "contrato")
    readonly_fields = [f.name for f in BM._meta.fields]
    inlines = [BMEventoInline]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(BMItem)
class BMItemAdmin(admin.ModelAdmin):
    list_display = ("bm", "item", "medida_atual", "valor_atual", "valor_aceito", "glosa")
    readonly_fields = [f.name for f in BMItem._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
