from django.urls import path
from . import views

urlpatterns = [
    # CSRF
    path('csrf/', views.get_csrf, name='get-csrf'),

    # Auth
    path('register/', views.register_user, name='register'),
    path('login/', views.login_user, name='login'),
    path('logout/', views.logout_user, name='logout'),
    path('me/', views.get_me, name='me'),

    # Events
    path('events/<int:event_id>/', views.update_event, name='update-event'),
    path('events/', views.events, name='events'),
    path('events/<int:event_id>/register/', views.register_for_event, name='register-for-event'),
    path('my-events/', views.my_events, name='my-events'),

    # Registrations
    path('my-registrations/', views.my_registrations, name='my-registrations'),

    # Admin

    # New API Routes
    # Student
    path('student/registrations/', views.student_registrations, name='student-registrations'),
    path('student/certificate/<int:event_id>/', views.student_certificate, name='student-certificate'),
    path('feedback/', views.submit_feedback, name='submit-feedback'),
    path('payment/razorpay/', views.payment_razorpay, name='payment-razorpay'),
    path('payment/verify/', views.payment_verify, name='payment-verify'),

    # Organizer

    # Admin
    path('admin/users/toggle/<int:user_id>/', views.toggle_user_status),

    # Common
    path('performance/', views.track_performance, name='track-performance'),
    path('cookies/consent/', views.cookies_consent, name='cookies-consent'),
]
