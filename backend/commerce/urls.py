from django.urls import path

from commerce.views.accounts import CuentaDetailView, CuentasView
from commerce.views.branches import AdminBranchDetail, AdminBranchList, SucursalesPublicasView
from commerce.views.catalog import (
    PublicProductDetailView,
    PublicProductListView,
    StaffProductDetailView,
    StaffProductListView,
    StaffProductPhotoView,
)
from commerce.views.categories import AdminCategoryDetail, AdminCategoryList, PublicCategoryList
from commerce.views.contact import PublicContactCreate
from commerce.views.customers import (
    CustomerLoginView,
    CustomerProfileView,
    CustomerQuoteList,
    CustomerSignupView,
)
from commerce.views.images import catalog_photo
from commerce.views.promotions import PublicPromotionList
from commerce.views.prices import (
    HistorialCatalogoView,
    ResolverSolicitudPrecioView,
    SolicitudesPrecioView,
)
from commerce.views.quotes import (
    PublicQuoteCreate,
    QuoteDetail,
    QuoteList,
    QuoteObservationListCreate,
)

urlpatterns = [
    path("sucursales/", SucursalesPublicasView.as_view(), name="sucursales-publicas"),
    path("categorias/", PublicCategoryList.as_view(), name="categorias-publicas"),
    path("promociones/", PublicPromotionList.as_view(), name="promociones-publicas"),
    path("productos/", PublicProductListView.as_view(), name="catalogo-publico"),
    path("productos/<int:pk>/", PublicProductDetailView.as_view(), name="producto-publico"),
    path("fotos/<str:filename>/", catalog_photo, name="foto-catalogo"),
    path("contacto/", PublicContactCreate.as_view(), name="crear-mensaje-contacto"),
    path("cotizaciones/", PublicQuoteCreate.as_view(), name="crear-cotizacion"),
    path("clientes/registro/", CustomerSignupView.as_view(), name="cliente-registro"),
    path("clientes/sesion/", CustomerLoginView.as_view(), name="cliente-sesion"),
    path("clientes/perfil/", CustomerProfileView.as_view(), name="cliente-perfil"),
    path("clientes/cotizaciones/", CustomerQuoteList.as_view(), name="cliente-cotizaciones"),
    path("gestion/productos/", StaffProductListView.as_view(), name="gestion-productos"),
    path("gestion/sucursales/", AdminBranchList.as_view(), name="gestion-sucursales"),
    path("gestion/sucursales/<int:pk>/", AdminBranchDetail.as_view(), name="gestion-sucursal"),
    path("gestion/categorias/", AdminCategoryList.as_view(), name="gestion-categorias"),
    path("gestion/categorias/<int:pk>/", AdminCategoryDetail.as_view(), name="gestion-categoria"),
    path("gestion/productos/<int:pk>/", StaffProductDetailView.as_view(), name="gestion-producto"),
    path("gestion/productos/<int:pk>/fotos/", StaffProductPhotoView.as_view(), name="gestion-foto"),
    path("gestion/cotizaciones/", QuoteList.as_view(), name="gestion-cotizaciones"),
    path("gestion/cotizaciones/<int:pk>/", QuoteDetail.as_view(), name="gestion-cotizacion"),
    path("gestion/cotizaciones/<int:pk>/observaciones/", QuoteObservationListCreate.as_view(),
         name="observaciones-cotizacion"),
    path("gestion/cuentas/", CuentasView.as_view(), name="gestion-cuentas"),
    path("gestion/cuentas/<int:pk>/", CuentaDetailView.as_view(), name="gestion-cuenta"),
    path("gestion/precios/", SolicitudesPrecioView.as_view(), name="solicitudes-precio"),
    path("gestion/precios/<int:pk>/resolver/", ResolverSolicitudPrecioView.as_view(), name="resolver-precio"),
    path("gestion/historial/", HistorialCatalogoView.as_view(), name="historial-catalogo"),
]
