from celery import shared_task
from .services.email_service import CampaignEmailService
import logging

logger = logging.getLogger(__name__)


@shared_task
def send_campaign_emails_async(campaign_id):
    '''
    Celery task to send campaign emails asynchronously
    '''
    logger.info(f"Starting email send for campaign {campaign_id}")
    result = CampaignEmailService.send_campaign_emails(campaign_id)
    logger.info(f"Email send completed for campaign {campaign_id}: {result}")
    return result


@shared_task
def send_single_email_async(campaign_id, customer_id):
    '''
    Celery task to send single email
    '''
    from .models import Campaign, Customer
    
    try:
        campaign = Campaign.objects.get(id=campaign_id)
        customer = Customer.objects.get(id=customer_id)
        result = CampaignEmailService.send_email_to_customer(campaign, customer)
        return result
    except Exception as e:
        logger.error(f"Error sending email: {str(e)}")
        return {'success': False, 'error': str(e)}