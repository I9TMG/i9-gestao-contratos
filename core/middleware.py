"""Guarda o usuário da requisição para a auditoria registrar quem alterou."""
import threading

_local = threading.local()


def usuario_atual():
    usuario = getattr(_local, "usuario", None)
    return usuario if usuario is not None and usuario.is_authenticated else None


class UsuarioAtualMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        _local.usuario = getattr(request, "user", None)
        try:
            return self.get_response(request)
        finally:
            _local.usuario = None
