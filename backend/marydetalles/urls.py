from django.contrib import admin
from django.urls import include, path


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/comercio/", include("commerce.urls")),
    path("api/", include("crm.urls")),
]
