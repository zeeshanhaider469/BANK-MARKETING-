# campaigns/services/email_service.py
from django.core.mail import EmailMultiAlternatives
from django.template import Template, Context
from django.conf import settings
from django.utils import timezone
from django.urls import reverse
import logging

logger = logging.getLogger(__name__)


class CampaignEmailService:
    """Service to handle campaign email sending"""
    
    @staticmethod
    def send_campaign_emails(campaign_id):
        """Send emails to all targeted customers in campaign"""
        from campaigns.models import Campaign, CampaignEmail, CampaignResponse
        from customers.models import Customer
        
        try:
            campaign = Campaign.objects.get(id=campaign_id)
            
            if 'email' not in campaign.channels:
                logger.warning(f"Email not enabled for campaign {campaign.id}")
                return {'success': False, 'message': 'Email channel not enabled'}
            
            if not campaign.email_template:
                logger.warning(f"No email template for campaign {campaign.id}")
                return {'success': False, 'message': 'No email template selected'}
            
            # Get all target customers
            target_customers = set()
            for segment in campaign.target_segments.all():
                target_customers.update(segment.customers.filter(
                    is_active=True,
                    email_verified=True
                ))
            
            sent_count = 0
            failed_count = 0
            
            for customer in target_customers:
                # Check if already sent
                existing_email = CampaignEmail.objects.filter(
                    campaign=campaign,
                    customer=customer
                ).first()
                
                if existing_email and existing_email.status != 'failed':
                    continue
                
                # Send email
                result = CampaignEmailService.send_email_to_customer(
                    campaign, 
                    customer
                )
                
                if result['success']:
                    sent_count += 1
                else:
                    failed_count += 1
            
            # Update campaign metrics
            campaign.emails_sent += sent_count
            campaign.last_sent_at = timezone.now()
            campaign.save(update_fields=['emails_sent', 'last_sent_at'])
            
            return {
                'success': True,
                'sent': sent_count,
                'failed': failed_count,
                'total_targets': len(target_customers)
            }
            
        except Exception as e:
            logger.error(f"Error sending campaign emails: {str(e)}")
            return {'success': False, 'message': str(e)}
    
    @staticmethod
    def send_email_to_customer(campaign, customer):
        """Send email to individual customer"""
        from campaigns.models import CampaignEmail, CampaignResponse
        
        try:
            # Prepare context for template
            context_dict = {
                'first_name': customer.first_name,
                'last_name': customer.last_name,
                'email': customer.email,
                'campaign_name': campaign.name,
                'customer_id': customer.customer_id,
                'unsubscribe_url': f"{settings.SITE_URL}/unsubscribe/",
            }
            
            # Render email template
            html_content = campaign.email_template.render(context_dict)
            text_content = campaign.email_template.text_content or campaign.message_content
            
            subject = campaign.email_subject or campaign.email_template.subject
            subject_template = Template(subject)
            subject = subject_template.render(Context(context_dict))
            
            # Create or update CampaignEmail record
            campaign_email, created = CampaignEmail.objects.get_or_create(
                campaign=campaign,
                customer=customer,
                defaults={
                    'email_to': customer.email,
                    'subject': subject,
                    'html_content': html_content,
                    'status': 'pending'
                }
            )
            
            # Add tracking pixel
            tracking_url = f"{settings.SITE_URL}/campaigns/track/open/{campaign_email.tracking_token}/"
            html_with_tracking = html_content + f'<img src="{tracking_url}" width="1" height="1" />'
            
            # Send email
            email = EmailMultiAlternatives(
                subject=subject,
                body=text_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[customer.email]
            )
            email.attach_alternative(html_with_tracking, "text/html")
            email.send()
            
            # Update status
            campaign_email.status = 'sent'
            campaign_email.sent_at = timezone.now()
            campaign_email.save()
            
            # Create response record
            CampaignResponse.objects.create(
                campaign=campaign,
                customer=customer,
                response_type='sent',
                channel='email'
            )
            
            logger.info(f"Email sent to {customer.email} for campaign {campaign.id}")
            return {'success': True}
            
        except Exception as e:
            logger.error(f"Failed to send email to {customer.email}: {str(e)}")
            
            # Update with error
            if 'campaign_email' in locals():
                campaign_email.status = 'failed'
                campaign_email.error_message = str(e)
                campaign_email.save()
            
            return {'success': False, 'error': str(e)}
    
    @staticmethod
    def track_email_open(tracking_token):
        """Track email open event"""
        from campaigns.models import CampaignEmail, CampaignResponse
        
        try:
            campaign_email = CampaignEmail.objects.get(tracking_token=tracking_token)
            
            # Update first open
            if not campaign_email.opened_at:
                campaign_email.opened_at = timezone.now()
                campaign_email.status = 'opened'
                
                # Update campaign metrics
                campaign = campaign_email.campaign
                campaign.emails_opened += 1
                campaign.save(update_fields=['emails_opened'])
                
                # Create response
                CampaignResponse.objects.create(
                    campaign=campaign_email.campaign,
                    customer=campaign_email.customer,
                    response_type='opened',
                    channel='email'
                )
            
            campaign_email.open_count += 1
            campaign_email.save()
            
            return True
        except CampaignEmail.DoesNotExist:
            return False
    
    @staticmethod
    def track_email_click(tracking_token, url):
        """Track email click event"""
        from campaigns.models import CampaignEmail, CampaignResponse
        
        try:
            campaign_email = CampaignEmail.objects.get(tracking_token=tracking_token)
            
            # Update first click
            if not campaign_email.clicked_at:
                campaign_email.clicked_at = timezone.now()
                campaign_email.status = 'clicked'
                
                # Update campaign metrics
                campaign = campaign_email.campaign
                campaign.emails_clicked += 1
                campaign.clicks += 1
                campaign.save(update_fields=['emails_clicked', 'clicks'])
                
                # Create response
                CampaignResponse.objects.create(
                    campaign=campaign_email.campaign,
                    customer=campaign_email.customer,
                    response_type='clicked',
                    channel='email',
                    metadata={'url': url}
                )
            
            campaign_email.click_count += 1
            campaign_email.save()
            
            return True
        except CampaignEmail.DoesNotExist:
            return False


class EmailTemplateService:
    """Service for managing email templates"""
    
    DEFAULT_TEMPLATE = '''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{campaign_name}}</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 600px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f4f4f4;
        }
        .email-container {
            background: white;
            border-radius: 10px;
            overflow: hidden;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }
        .header h1 {
            margin: 0;
            font-size: 28px;
        }
        .content {
            padding: 30px;
        }
        .button {
            display: inline-block;
            padding: 14px 35px;
            background: #667eea;
            color: white !important;
            text-decoration: none;
            border-radius: 5px;
            margin: 20px 0;
            font-weight: bold;
        }
        .footer {
            text-align: center;
            padding: 20px;
            background: #f8f9fa;
            color: #666;
            font-size: 12px;
        }
        .footer a {
            color: #667eea;
            text-decoration: none;
        }
    </style>
</head>
<body>
    <div class="email-container">
        <div class="header">
            <h1>{{campaign_name}}</h1>
        </div>
        <div class="content">
            <h2>Dear {{first_name}},</h2>
            
            <p>We have an exciting offer just for you!</p>
            
            <p style="font-size: 18px; font-weight: bold; color: #667eea;">
                Special Banking Offer
            </p>
            
            <p>As a valued customer, you're eligible for exclusive benefits. Don't miss this limited-time opportunity to enhance your banking experience.</p>
            
            <p>Here's what we're offering:</p>
            <ul>
                <li>Premium account benefits</li>
                <li>Lower interest rates</li>
                <li>Exclusive rewards program</li>
            </ul>
            
            <center>
                <a href="#" class="button">Learn More</a>
            </center>
            
            <p>If you have any questions, feel free to contact our support team.</p>
            
            <p>Best regards,<br>
            <strong>Your Bank Team</strong></p>
        </div>
        <div class="footer">
            <p>© 2024 Your Bank. All rights reserved.</p>
            <p><a href="{{unsubscribe_url}}">Unsubscribe</a> | <a href="#">Privacy Policy</a></p>
            <p>Customer ID: {{customer_id}}</p>
        </div>
    </div>
</body>
</html>'''
    
    WELCOME_TEMPLATE = '''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Welcome to {{campaign_name}}</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 600px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f4f4f4;
        }
        .email-container {
            background: white;
            border-radius: 10px;
            overflow: hidden;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        .header {
            background: linear-gradient(135deg, #10b981 0%, #059669 100%);
            color: white;
            padding: 40px 30px;
            text-align: center;
        }
        .content {
            padding: 30px;
        }
        .button {
            display: inline-block;
            padding: 14px 35px;
            background: #10b981;
            color: white !important;
            text-decoration: none;
            border-radius: 5px;
            margin: 20px 0;
        }
        .footer {
            text-align: center;
            padding: 20px;
            background: #f8f9fa;
            color: #666;
            font-size: 12px;
        }
    </style>
</head>
<body>
    <div class="email-container">
        <div class="header">
            <h1>Welcome, {{first_name}}! 🎉</h1>
        </div>
        <div class="content">
            <h2>Thank you for joining us!</h2>
            
            <p>We're excited to have you as part of our banking family. Your account has been successfully created.</p>
            
            <p><strong>What's next?</strong></p>
            <ul>
                <li>Complete your profile</li>
                <li>Explore our services</li>
                <li>Set up your preferences</li>
            </ul>
            
            <center>
                <a href="#" class="button">Get Started</a>
            </center>
            
            <p>Best regards,<br>Your Bank Team</p>
        </div>
        <div class="footer">
            <p>© 2024 Your Bank. All rights reserved.</p>
            <p><a href="{{unsubscribe_url}}">Unsubscribe</a></p>
        </div>
    </div>
</body>
</html>'''
    
    @staticmethod
    def create_default_templates():
        """Create default email templates"""
        from campaigns.models import EmailTemplate
        
        templates = [
            {
                'name': 'Default Promotional Template',
                'subject': 'Special Offer for {{first_name}}!',
                'template_type': 'promotional',
                'html_content': EmailTemplateService.DEFAULT_TEMPLATE,
                'text_content': 'Dear {{first_name}}, We have an exciting offer for you! Visit our website to learn more.',
                'is_active': True
            },
            {
                'name': 'Welcome Email Template',
                'subject': 'Welcome to {{campaign_name}}, {{first_name}}!',
                'template_type': 'welcome',
                'html_content': EmailTemplateService.WELCOME_TEMPLATE,
                'text_content': 'Welcome {{first_name}}! Thank you for joining us.',
                'is_active': True
            },
            {
                'name': 'Newsletter Template',
                'subject': 'Monthly Newsletter - {{campaign_name}}',
                'template_type': 'newsletter',
                'html_content': EmailTemplateService.DEFAULT_TEMPLATE,
                'text_content': 'Monthly newsletter content here.',
                'is_active': True
            }
        ]
        
        created_count = 0
        for template_data in templates:
            template, created = EmailTemplate.objects.get_or_create(
                name=template_data['name'],
                defaults=template_data
            )
            if created:
                created_count += 1
        
        return created_count