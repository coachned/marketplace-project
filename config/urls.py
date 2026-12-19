"""Routes principales du projet."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('panier/', include('panier.urls')),
    path('commande/', include('commandes.urls')),
    path('', include('catalogue.urls')),
]

# En développement, Django sert lui-même les images envoyées (MEDIA)
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
