from django.urls import path
from django.contrib.auth.views import LogoutView
from . import views
app_name = 'accounts'
urlpatterns = [
    path('', views.home, name='home'),
    path('signup/', views.signup, name='signup'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.accounts_logout, name='logout'),
    path('verify-otp/', views.user_verify_otp, name='user_verify_otp'),
    
    # Email Verification
    path('verify-email/<uuid:token>/', views.user_verify_email, name='user_verify_email'),
    path('resend-verification/', views.user_resend_verification, name='user_resend_verification'),
    
    # Profile & Settings
    path('profile/', views.profile, name='profile'),
    path('profile/edit/', views.edit_profile, name='edit_profile'),
    path('profile/change-password/', views.change_password, name='change_password'),
    
    # Two-Factor Authentication
    path('enable-2fa/', views.user_enable_2fa, name='user_enable_2fa'),
    
    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),
]