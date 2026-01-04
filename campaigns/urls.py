# campaigns/urls.py (Complete Enhanced Version)
from django.urls import path
from . import views

urlpatterns = [
    # ============================================
    # CAMPAIGN URLS
    # ============================================
    path('', views.campaign_list, name='campaign_list'),
    path('<int:pk>/', views.campaign_detail, name='campaign_detail'),
    path('create/', views.campaign_create, name='campaign_create'),
    path('<int:pk>/edit/', views.campaign_edit, name='campaign_edit'),
    path('<int:pk>/delete/', views.campaign_delete, name='campaign_delete'),
    path('<int:pk>/metrics/', views.campaign_update_metrics, name='campaign_update_metrics'),
    
    # ============================================
    # EMAIL CAMPAIGN URLS
    # ============================================
    path('<int:pk>/send-emails/', views.campaign_send_emails, name='campaign_send_emails'),
    path('<int:pk>/email-preview/', views.campaign_email_preview, name='campaign_email_preview'),
    
    # ============================================
    # WIDGET URLS
    # ============================================
    path('<int:pk>/widget-code/', views.get_widget_code, name='get_widget_code'),
    path('widget-preview/<uuid:widget_code>/', views.widget_preview, name='widget_preview'),
    
    # ============================================
    # EMAIL TEMPLATE URLS
    # ============================================
    path('email-templates/', views.email_template_list, name='email_template_list'),
    path('email-templates/create/', views.email_template_create, name='email_template_create'),
    path('email-templates/<int:pk>/edit/', views.email_template_edit, name='email_template_edit'),
    
    # ============================================
    # SEGMENT URLS
    # ============================================
    path('segments/', views.segment_list, name='segment_list'),
    path('segments/<int:pk>/', views.segment_detail, name='segment_detail'),
    path('segments/create/', views.segment_create, name='segment_create'),
    path('segments/<int:pk>/edit/', views.segment_edit, name='segment_edit'),
    path('segments/<int:pk>/delete/', views.segment_delete, name='segment_delete'),
    
    # ============================================
    # TRACKING URLS (Public - no login required)
    # ============================================
    path('track/open/<uuid:tracking_token>/', views.track_email_open, name='track_email_open'),
    path('track/click/<uuid:tracking_token>/', views.track_email_click, name='track_email_click'),
    
    # ============================================
    # WIDGET API URLS (Public - CSRF exempt)
    # ============================================
    path('api/widget/<uuid:widget_code>/', views.widget_api, name='widget_api'),
    path('api/widget/<uuid:widget_code>/click/', views.widget_track_click, name='widget_track_click'),
    path('api/widget/<uuid:widget_code>/conversion/', views.widget_track_conversion, name='widget_track_conversion'),
    path('<int:pk>/analytics/', 
         views.campaign_analytics, 
         name='campaign_analytics'),
    
    path('<int:pk>/cost-settings/', 
         views.campaign_cost_settings, 
         name='campaign_cost_settings'),
    
    path('<int:pk>/export-analytics/', 
         views.export_campaign_analytics, 
         name='export_campaign_analytics'),
]