from core.permissoes import ACOES, contratos_visiveis, pode


def navegacao(request):
    usuario = getattr(request, "user", None)
    if not usuario or not usuario.is_authenticated:
        return {}
    return {
        "contratos_menu": contratos_visiveis(usuario).select_related("cliente").order_by("codigo"),
        "pode": {acao: pode(usuario, acao) for acao in ACOES},
    }
