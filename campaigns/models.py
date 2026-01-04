# campaigns/models.py (COMPLETE VERSION)
from django.db import models
from django.utils import timezone
from django.template import Template, Context
from accounts.models import User
from customers.models import Customer
import uuid

class Segment(models.Model):
    """Customer Segmentation Model"""
    
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    criteria = models.JSONField(default=dict, help_text="Segmentation rules in JSON format")
    customer_count = models.IntegerField(default=0)
    customers = models.ManyToManyField(Customer, related_name='segments', blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_segments')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Segment'
        verbose_name_plural = 'Segments'
    
    def __str__(self):
        return f"{self.name} ({self.customer_count} customers)"
    
    def update_customer_count(self):
        """Update the customer count"""
        self.customer_count = self.customers.count()
        self.save(update_fields=['customer_count'])


class EmailTemplate(models.Model):
    """Email Template Model for campaigns"""
    
    TEMPLATE_TYPES = [
        ('promotional', 'Promotional'),
        ('transactional', 'Transactional'),
        ('newsletter', 'Newsletter'),
        ('welcome', 'Welcome'),
        ('announcement', 'Announcement'),
    ]
    
    name = models.CharField(max_length=200)
    subject = models.CharField(max_length=300)
    template_type = models.CharField(max_length=50, choices=TEMPLATE_TYPES, default='promotional')
    html_content = models.TextField(help_text="HTML email template with Django template tags")
    text_content = models.TextField(blank=True, help_text="Plain text version")
    
    # Template variables guide
    available_variables = models.TextField(
        default="{{first_name}}, {{last_name}}, {{email}}, {{campaign_name}}",
        help_text="Available template variables"
    )
    
    preview_image = models.ImageField(upload_to='email_templates/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return self.name
    
    def render(self, context_dict):
        """Render template with context"""
        template = Template(self.html_content)
        context = Context(context_dict)
        return template.render(context)


class Campaign(models.Model):
    """Marketing Campaign Model"""
    
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('scheduled', 'Scheduled'),
        ('active', 'Active'),
        ('paused', 'Paused'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    OBJECTIVE_CHOICES = [
        ('awareness', 'Brand Awareness'),
        ('engagement', 'Customer Engagement'),
        ('conversion', 'Lead Conversion'),
        ('retention', 'Customer Retention'),
        ('upsell', 'Upsell/Cross-sell'),
    ]
    
    CHANNEL_CHOICES = [
        ('email', 'Email'),
        ('sms', 'SMS'),
        ('phone', 'Phone Call'),
        ('social', 'Social Media'),
        ('web', 'Website'),
        ('mobile', 'Mobile App'),
        ('widget', 'Website Widget'),
    ]
    
    # Basic Information
    name = models.CharField(max_length=200)
    description = models.TextField()
    objective = models.CharField(max_length=50, choices=OBJECTIVE_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    
    # Target Audience
    target_segments = models.ManyToManyField(Segment, related_name='campaigns', blank=True)
    
    # Campaign Details
    channels = models.JSONField(default=list, help_text="List of channels to use")
    message_content = models.TextField(blank=True, help_text="Campaign message template")
    
    # Email specific
    email_template = models.ForeignKey(
        EmailTemplate, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='campaigns'
    )
    email_subject = models.CharField(max_length=300, blank=True)
    
    # Widget specific
    widget_enabled = models.BooleanField(default=False)
    widget_code = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    widget_config = models.JSONField(
        default=dict,
        blank=True,
        help_text="Widget configuration (position, colors, etc.)"
    )
    
    # Budget & Timeline
    budget = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    spent = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    start_date = models.DateField()
    end_date = models.DateField()
    
    # Performance Metrics
    impressions = models.IntegerField(default=0)
    clicks = models.IntegerField(default=0)
    conversions = models.IntegerField(default=0)
    revenue = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    # Email specific metrics
    emails_sent = models.IntegerField(default=0)
    emails_delivered = models.IntegerField(default=0)
    emails_opened = models.IntegerField(default=0)
    emails_clicked = models.IntegerField(default=0)
    emails_bounced = models.IntegerField(default=0)
    unsubscribed = models.IntegerField(default=0)
    
    # Relationships
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_campaigns')
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_sent_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Campaign'
        verbose_name_plural = 'Campaigns'
    
    def __str__(self):
        return f"{self.name} ({self.get_status_display()})"
    
    def save(self, *args, **kwargs):
        """Override save to set default widget config if empty"""
        if self.widget_enabled and not self.widget_config:
            self.widget_config = {
                'position': 'bottom-right',
                'color': '#667eea',
                'backgroundColor': '#ffffff',
                'textColor': '#333333',
                'buttonText': 'Learn More',
                'showCloseButton': True,
                'animation': 'slide',
                'delay': 2000,
                'actionUrl': '',
            }
        super().save(*args, **kwargs)
    
    @property
    def roi(self):
        """Calculate Return on Investment"""
        if self.budget > 0:
            return ((self.revenue - self.budget) / self.budget) * 100
        return 0
    
    @property
    def conversion_rate(self):
        """Calculate conversion rate"""
        if self.clicks > 0:
            return (self.conversions / self.clicks) * 100
        return 0
    
    @property
    def click_through_rate(self):
        """Calculate click-through rate"""
        if self.impressions > 0:
            return (self.clicks / self.impressions) * 100
        return 0
    
    @property
    def email_open_rate(self):
        """Calculate email open rate"""
        if self.emails_delivered > 0:
            return (self.emails_opened / self.emails_delivered) * 100
        return 0
    
    @property
    def email_click_rate(self):
        """Calculate email click rate"""
        if self.emails_delivered > 0:
            return (self.emails_clicked / self.emails_delivered) * 100
        return 0
    
    @property
    def is_active(self):
        """Check if campaign is currently active"""
        today = timezone.now().date()
        return (self.status == 'active' and 
                self.start_date <= today <= self.end_date)
    
    def get_total_target_customers(self):
        """Get total number of targeted customers"""
        customer_ids = set()
        for segment in self.target_segments.all():
            customer_ids.update(segment.customers.values_list('id', flat=True))
        return len(customer_ids)
    
    def get_widget_embed_code(self, request=None):
        """Generate embed code for website widget"""
        if not self.widget_enabled:
            return None
        
        # Build the base URL
        if request:
            base_url = request.build_absolute_uri('/')[:-1]
        else:
            base_url = 'https://yourdomain.com'
        
        config = self.widget_config or {}
        
        embed_code = f'''<!-- Bank Marketing Campaign Widget -->
<div id="bm-widget-{self.widget_code}"></div>
<script src="{base_url}/static/js/widget.js"></script>
<script>
  BMWidget.init({{
    widgetId: '{self.widget_code}',
    campaignId: {self.id},
    position: '{config.get('position', 'bottom-right')}',
    color: '{config.get('color', '#667eea')}',
    backgroundColor: '{config.get('backgroundColor', '#ffffff')}',
    textColor: '{config.get('textColor', '#333333')}',
    buttonText: '{config.get('buttonText', 'Learn More')}',
    showCloseButton: {str(config.get('showCloseButton', True)).lower()},
    animation: '{config.get('animation', 'slide')}',
    delay: {config.get('delay', 2000)},
    actionUrl: '{config.get('actionUrl', '')}'
  }});
</script>'''
        
        return embed_code


class CampaignEmail(models.Model):
    """Track individual email sends for campaigns"""
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('sent', 'Sent'),
        ('delivered', 'Delivered'),
        ('opened', 'Opened'),
        ('clicked', 'Clicked'),
        ('bounced', 'Bounced'),
        ('failed', 'Failed'),
        ('unsubscribed', 'Unsubscribed'),
    ]
    
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name='campaign_emails')
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='campaign_emails')
    
    email_to = models.EmailField()
    subject = models.CharField(max_length=300)
    html_content = models.TextField()
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Tracking
    sent_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    opened_at = models.DateTimeField(null=True, blank=True)
    clicked_at = models.DateTimeField(null=True, blank=True)
    
    open_count = models.IntegerField(default=0)
    click_count = models.IntegerField(default=0)
    
    # Tracking tokens
    tracking_token = models.UUIDField(default=uuid.uuid4, unique=True)
    
    error_message = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        unique_together = ['campaign', 'customer']
    
    def __str__(self):
        return f"{self.campaign.name} - {self.email_to}"


class CampaignResponse(models.Model):
    """Track customer responses to campaigns"""
    
    RESPONSE_CHOICES = [
        ('sent', 'Sent'),
        ('delivered', 'Delivered'),
        ('opened', 'Opened'),
        ('clicked', 'Clicked'),
        ('converted', 'Converted'),
        ('bounced', 'Bounced'),
        ('unsubscribed', 'Unsubscribed'),
    ]
    
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name='responses')
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='campaign_responses')
    
    response_type = models.CharField(max_length=20, choices=RESPONSE_CHOICES)
    channel = models.CharField(max_length=20)
    
    response_date = models.DateTimeField(auto_now_add=True)
    metadata = models.JSONField(default=dict, blank=True)
    
    class Meta:
        ordering = ['-response_date']
    
    def __str__(self):
        return f"{self.campaign.name} - {self.customer.email} ({self.response_type})"


class CampaignAnalytics(models.Model):
    """Daily analytics snapshot for campaigns"""
    
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name='analytics')
    date = models.DateField()
    
    daily_impressions = models.IntegerField(default=0)
    daily_clicks = models.IntegerField(default=0)
    daily_conversions = models.IntegerField(default=0)
    daily_spent = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    daily_revenue = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    # Email metrics
    daily_emails_sent = models.IntegerField(default=0)
    daily_emails_opened = models.IntegerField(default=0)
    daily_emails_clicked = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['-date']
        unique_together = ['campaign', 'date']
    
    def __str__(self):
        return f"{self.campaign.name} - {self.date}"