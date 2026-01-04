# campaigns/management/commands/update_campaign_analytics.py
from django.core.management.base import BaseCommand
from django.utils import timezone
from campaigns.models import Campaign, CampaignAnalytics


class Command(BaseCommand):
    help = 'Update daily campaign analytics'
    
    def handle(self, *args, **options):
        today = timezone.now().date()
        
        active_campaigns = Campaign.objects.filter(
            status__in=['active', 'scheduled']
        )
        
        self.stdout.write(
            f'\nUpdating analytics for {active_campaigns.count()} active campaigns...\n'
        )
        
        for campaign in active_campaigns:
            # Get or create today's analytics
            analytics, created = CampaignAnalytics.objects.get_or_create(
                campaign=campaign,
                date=today,
                defaults={
                    'daily_impressions': 0,
                    'daily_clicks': 0,
                    'daily_conversions': 0,
                    'daily_spent': 0,
                    'daily_revenue': 0,
                    'daily_emails_sent': 0,
                    'daily_emails_opened': 0,
                    'daily_emails_clicked': 0,
                }
            )
            
            if created:
                self.stdout.write(
                    self.style.SUCCESS(
                        f'✓ Created analytics record for {campaign.name}'
                    )
                )
            else:
                self.stdout.write(
                    f'  Analytics already exist for {campaign.name}'
                )
        
        self.stdout.write(
            self.style.SUCCESS('\n✓ Analytics update completed')
        )
