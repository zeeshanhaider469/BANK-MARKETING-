# campaigns/admin.py (Fixed Version)
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from .models import (
    Campaign, Segment, CampaignResponse, 
    CampaignAnalytics, EmailTemplate, CampaignEmail
)


@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    """Admin interface for Campaign model"""
    
    list_display = [
        'name', 'status_badge', 'objective', 'start_date', 'end_date',
        'email_stats', 'widget_stats', 'budget', 'roi_display', 'created_by'
    ]
    list_filter = ['status', 'objective', 'start_date', 'created_at']
    search_fields = ['name', 'description']
    filter_horizontal = ['target_segments']
    readonly_fields = [
        'created_at', 'updated_at', 'created_by',
        'widget_code', 'last_sent_at',
        'emails_sent', 'emails_opened', 'emails_clicked'
    ]
    date_hierarchy = 'start_date'
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'description', 'objective', 'status')
        }),
        ('Target & Content', {
            'fields': ('target_segments', 'channels', 'message_content')
        }),
        ('Email Configuration', {
            'fields': ('email_template', 'email_subject'),
            'classes': ('collapse',)
        }),
        ('Widget Configuration', {
            'fields': ('widget_enabled', 'widget_code', 'widget_config'),
            'classes': ('collapse',)
        }),
        ('Budget & Timeline', {
            'fields': ('budget', 'spent', 'start_date', 'end_date')
        }),
        ('Performance Metrics', {
            'fields': (
                'impressions', 'clicks', 'conversions', 'revenue',
                'emails_sent', 'emails_opened', 'emails_clicked'
            )
        }),
        ('Metadata', {
            'fields': ('created_by', 'created_at', 'updated_at', 'last_sent_at'),
            'classes': ('collapse',)
        }),
    )
    
    def status_badge(self, obj):
        colors = {
            'draft': '#6c757d',
            'scheduled': '#0dcaf0',
            'active': '#198754',
            'paused': '#ffc107',
            'completed': '#6610f2',
            'cancelled': '#dc3545'
        }
        return format_html(
            '<span style="background: {}; color: white; padding: 5px 10px; '
            'border-radius: 5px; font-weight: bold;">{}</span>',
            colors.get(obj.status, '#6c757d'),
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'
    
    def email_stats(self, obj):
        if obj.emails_sent > 0:
            return format_html(
                'Sent: {} | Opened: {} ({}%)',
                obj.emails_sent,
                obj.emails_opened,
                round(obj.email_open_rate, 1)
            )
        return '-'
    email_stats.short_description = 'Email Performance'
    
    def widget_stats(self, obj):
        if obj.widget_enabled:
            return format_html(
                'Views: {} | Clicks: {}',
                obj.impressions,
                obj.clicks
            )
        return 'Not Enabled'
    widget_stats.short_description = 'Widget Stats'
    
    def roi_display(self, obj):
        roi = obj.roi
        color = '#198754' if roi > 0 else '#dc3545'
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}%</span>',
            color, 
            round(roi, 1)
        )
    roi_display.short_description = 'ROI'
    
    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(Segment)
class SegmentAdmin(admin.ModelAdmin):
    """Admin interface for Segment model"""
    
    list_display = ['name', 'customer_count_display', 'criteria_summary', 'created_by', 'created_at']
    search_fields = ['name', 'description']
    readonly_fields = ['customer_count', 'created_at', 'updated_at', 'created_by']
    filter_horizontal = ['customers']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'description')
        }),
        ('Criteria', {
            'fields': ('criteria',)
        }),
        ('Statistics', {
            'fields': ('customer_count', 'customers')
        }),
        ('Metadata', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def customer_count_display(self, obj):
        return format_html(
            '<strong style="color: #0d6efd;">{}</strong> customers',
            obj.customer_count
        )
    customer_count_display.short_description = 'Customers'
    
    def criteria_summary(self, obj):
        if obj.criteria:
            items = [f"{k}: {v}" for k, v in list(obj.criteria.items())[:3]]
            return ', '.join(items)
        return 'No criteria'
    criteria_summary.short_description = 'Criteria'
    
    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(EmailTemplate)
class EmailTemplateAdmin(admin.ModelAdmin):
    """Admin interface for Email Template model"""
    
    list_display = ['name', 'template_type', 'subject', 'is_active', 'campaigns_count', 'created_at']
    list_filter = ['template_type', 'is_active', 'created_at']
    search_fields = ['name', 'subject']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'subject', 'template_type', 'is_active')
        }),
        ('Content', {
            'fields': ('html_content', 'text_content')
        }),
        ('Template Variables', {
            'fields': ('available_variables',),
            'classes': ('collapse',)
        }),
        ('Preview', {
            'fields': ('preview_image',)
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def campaigns_count(self, obj):
        count = obj.campaigns.count()
        if count > 0:
            url = reverse('admin:campaigns_campaign_changelist') + f'?email_template__id__exact={obj.id}'
            return format_html('<a href="{}">{} campaigns</a>', url, count)
        return '0 campaigns'
    campaigns_count.short_description = 'Used in'


@admin.register(CampaignEmail)
class CampaignEmailAdmin(admin.ModelAdmin):
    """Admin interface for Campaign Email model"""
    
    list_display = [
        'campaign', 'email_to', 'status_badge', 
        'sent_at', 'opened_at', 'open_count', 'click_count'
    ]
    list_filter = ['status', 'sent_at', 'opened_at']
    search_fields = ['email_to', 'campaign__name', 'customer__email']
    readonly_fields = [
        'tracking_token', 'sent_at', 'delivered_at', 
        'opened_at', 'clicked_at', 'created_at', 'updated_at'
    ]
    date_hierarchy = 'sent_at'
    
    fieldsets = (
        ('Email Information', {
            'fields': ('campaign', 'customer', 'email_to', 'subject', 'status')
        }),
        ('Content', {
            'fields': ('html_content',),
            'classes': ('collapse',)
        }),
        ('Tracking', {
            'fields': (
                'tracking_token', 'open_count', 'click_count',
                'sent_at', 'delivered_at', 'opened_at', 'clicked_at'
            )
        }),
        ('Error Information', {
            'fields': ('error_message',),
            'classes': ('collapse',)
        }),
    )
    
    def status_badge(self, obj):
        colors = {
            'pending': '#6c757d',
            'sent': '#0dcaf0',
            'delivered': '#198754',
            'opened': '#0d6efd',
            'clicked': '#6610f2',
            'bounced': '#dc3545',
            'failed': '#dc3545'
        }
        return format_html(
            '<span style="background: {}; color: white; padding: 3px 8px; '
            'border-radius: 3px; font-size: 11px;">{}</span>',
            colors.get(obj.status, '#6c757d'),
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'
    
    def has_add_permission(self, request):
        return False


@admin.register(CampaignResponse)
class CampaignResponseAdmin(admin.ModelAdmin):
    """Admin interface for Campaign Response model"""
    
    list_display = [
        'campaign', 'customer', 'response_type', 'channel', 'response_date'
    ]
    list_filter = ['response_type', 'channel', 'response_date']
    search_fields = ['campaign__name', 'customer__email']
    readonly_fields = ['response_date']
    date_hierarchy = 'response_date'
    
    def has_add_permission(self, request):
        return False


@admin.register(CampaignAnalytics)
class CampaignAnalyticsAdmin(admin.ModelAdmin):
    """Admin interface for Campaign Analytics model"""
    
    list_display = [
        'campaign', 'date', 'daily_impressions', 'daily_clicks',
        'daily_conversions', 'daily_emails_sent', 'daily_revenue'
    ]
    list_filter = ['date']
    search_fields = ['campaign__name']
    date_hierarchy = 'date'
    
    def has_add_permission(self, request):
        return False