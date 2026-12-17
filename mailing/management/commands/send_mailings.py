from django.core.management.base import BaseCommand
from django.utils import timezone

from mailing.models import Mailing
from mailing.services import send_mailing


class Command(BaseCommand):
    help = 'Запускает все активные рассылки, попадающие в текущее окно времени'

    def handle(self, *args, **options):
        now = timezone.now()
        mailings = Mailing.objects.filter(
            is_active=True,
            start_time__lte=now,
            end_time__gte=now,
        )

        if not mailings.exists():
            self.stdout.write(self.style.WARNING('Нет активных рассылок для запуска в данный момент.'))
            return

        for mailing in mailings:
            ok, msg = send_mailing(mailing)
            if ok:
                self.stdout.write(self.style.SUCCESS(f'Рассылка #{mailing.pk}: {msg}'))
            else:
                self.stdout.write(self.style.ERROR(f'Рассылка #{mailing.pk}: {msg}'))
