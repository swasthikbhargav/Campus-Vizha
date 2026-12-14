from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView

# Page view helper: maps URL paths to HTML templates in project root
def page(template_name):
    return TemplateView.as_view(template_name=template_name)


urlpatterns = [
    # Django Admin panel
    path('django-admin/', admin.site.urls),

    # REST API endpoints
    path('api/', include('core.urls')),

    # -----------------------------------------------------------------------
    # Frontend Page Routes
    # All HTML files are served as Django templates from the project root.
    # -----------------------------------------------------------------------
    path('',                    page('index.html'),               name='home'),
    path('login/',              page('login.html'),               name='login'),
    path('register/',           page('register.html'),            name='register'),
    path('events/',             page('events.html'),              name='events'),
    path('event-details/',      page('event-details.html'),       name='event-details'),
    path('student-dashboard/',  page('student-dashboard.html'),   name='student-dashboard'),
    path('organizer-dashboard/', page('organizer-dashboard.html'), name='organizer-dashboard'),
    path('admin-dashboard/',    page('admin-dashboard.html'),     name='admin-dashboard'),
    path('registrations/',      page('registrations.html'),       name='registrations'),
    path('profile/',            page('profile.html'),             name='profile'),
    path('certificate/',        page('certificate.html'),         name='certificate'),
    path('forgot-password/',    page('forgot-password.html'),     name='forgot-password'),
    path('reset-confirm/',      page('reset-confirm.html'),      name='reset-confirm'),
]

# Serve static files (css, js, assets) from project root in development
from django.conf import settings
from django.conf.urls.static import static

if settings.DEBUG:
    urlpatterns += static('/css/', document_root=settings.BASE_DIR / 'css')
    urlpatterns += static('/js/', document_root=settings.BASE_DIR / 'js')
    urlpatterns += static('/assets/', document_root=settings.BASE_DIR / 'assets')
    # If there is a root logo.png or similar
    from django.views.static import serve
    urlpatterns += [path('logo.png', serve, {'path': 'logo.png', 'document_root': settings.BASE_DIR})]
