# campaigns/management/commands/cleanup_old_analytics.py
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from campaigns.models import CampaignAnalytics


class Command(BaseCommand):
    help = 'Clean up old campaign analytics data'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=90,
            help='Delete analytics older than this many days (default: 90)'
        )
        
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be deleted without actually deleting'
        )
    
    def handle(self, *args, **options):
        days = options['days']
        dry_run = options['dry_run']
        
        cutoff_date = timezone.now().date() - timedelta(days=days)
        
        old_analytics = CampaignAnalytics.objects.filter(
            date__lt=cutoff_date
        )
        
        count = old_analytics.count()
        
        if count == 0:
            self.stdout.write(
                self.style.SUCCESS(
                    f'No analytics older than {days} days found.'
                )
            )
            return
        
        self.stdout.write(
            f'\nFound {count} analytics record(s) older than {days} days '
            f'(before {cutoff_date})'
        )
        
        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    '[DRY RUN] Would delete these records. '
                    'Remove --dry-run to actually delete.'
                )
            )
            return
        
        # Delete old records
        deleted_count, _ = old_analytics.delete()
        
        self.stdout.write(
            self.style.SUCCESS(
                f'✓ Successfully deleted {deleted_count} old analytics record(s)'
            )
        )

