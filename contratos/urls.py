from django.urls import path

from contratos import views

urlpatterns = [
    path("", views.lista, name="contratos"),
    path("<int:pk>/", views.detalhe, name="contrato"),
    path("<int:pk>/importar-eap/", views.importar_eap, name="importar_eap"),
    path("<int:pk>/importar-eap/previa/", views.previa_eap, name="previa_eap"),
    path("<int:pk>/api/resumo/", views.api_resumo, name="api_resumo"),
    path("<int:pk>/faturamento/", views.configurar_faturamento, name="configurar_faturamento"),
]
