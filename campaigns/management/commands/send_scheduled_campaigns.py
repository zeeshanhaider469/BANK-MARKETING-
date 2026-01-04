# campaigns/management/commands/send_scheduled_campaigns.py
from django.core.management.base import BaseCommand
from django.utils import timezone
from campaigns.models import Campaign
from campaigns.services.email_service import CampaignEmailService


class Command(BaseCommand):
    help = 'Send emails for scheduled campaigns that should start today'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be sent without actually sending',
        )
    
    def handle(self, *args, **options):
        today = timezone.now().date()
        dry_run = options.get('dry_run', False)
        
        # Get campaigns that should be sent today
        campaigns = Campaign.objects.filter(
            status='scheduled',
            start_date=today,
            channels__contains=['email']
        )
        
        if not campaigns.exists():
            self.stdout.write(
                self.style.WARNING('No scheduled campaigns for today.')
            )
            return
        
        self.stdout.write(
            f'\nFound {campaigns.count()} campaign(s) scheduled for today:\n'
        )
        
        for campaign in campaigns:
            target_count = campaign.get_total_target_customers()
            
            self.stdout.write(f'\n📧 Campaign: {campaign.name}')
            self.stdout.write(f'   Targets: {target_count} customers')
            self.stdout.write(f'   Budget: ${campaign.budget}')
            
            if dry_run:
                self.stdout.write(
                    self.style.WARNING('   [DRY RUN] Would send emails')
                )
                continue
            
            # Send emails
            self.stdout.write('   Sending emails...')
            result = CampaignEmailService.send_campaign_emails(campaign.id)
            
            if result['success']:
                # Update campaign status
                campaign.status = 'active'
                campaign.save()
                
                self.stdout.write(
                    self.style.SUCCESS(
                        f'   ✓ Sent {result["sent"]} emails '
                        f'(Failed: {result["failed"]})'
                    )
                )
            else:
                self.stdout.write(
                    self.style.ERROR(
                        f'   ✗ Failed: {result["message"]}'
                    )
                )
        
        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    '\n[DRY RUN] No emails were actually sent. '
                    'Remove --dry-run to send emails.'
                )
            )
