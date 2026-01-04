from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from accounts import views as accounts_views

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Root shows accounts home
    path('', accounts_views.home, name='home'),
    
    # Staff/Admin URLs (other accounts URLs)
    path('accounts/', include('accounts.urls', namespace='accounts')),
    
    # Customer URLs
    path('customer/', include('customers.urls')),
    path('accounts/', include('customers.staff_urls', namespace='staff')),
    path('campaigns/', include('campaigns.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)