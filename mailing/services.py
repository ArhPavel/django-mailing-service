from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from mailing.models import Mailing, MailingAttempt


def send_mailing(mailing: Mailing) -> tuple[bool, str]:
    """
    Выполняет отправку рассылки по требованию.
    Возвращает кортеж (успех: bool, сообщение_для_пользователя: str).
    """
    now = timezone.now()

    if not mailing.is_active:
        return False, 'Рассылка отключена менеджером. Запуск невозможен.'

    if not (mailing.start_time <= now <= mailing.end_time):
        return False, 'Отправка невозможна: текущее время выходит за рамки расписания рассылки.'

    recipients = mailing.recipients.all()
    if not recipients.exists():
        return False, 'В рассылке не выбрано ни одного получателя.'

    # Актуализируем статус рассылки
    mailing.status = Mailing.STATUS_STARTED
    mailing.save(update_fields=['status'])

    success_count = 0
    error_count = 0

    for recipient in recipients:
        try:
            send_mail(
                subject=mailing.message.subject,
                message=mailing.message.body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient.email],
                fail_silently=False,
            )
            MailingAttempt.objects.create(
                status=MailingAttempt.STATUS_SUCCESS,
                server_response=f'Письмо успешно доставлено получателю {recipient.email}',
                mailing=mailing,
            )
            success_count += 1
        except Exception as e:
            MailingAttempt.objects.create(
                status=MailingAttempt.STATUS_FAILED,
                server_response=f'Ошибка при отправке на {recipient.email}: {e}',
                mailing=mailing,
            )
            error_count += 1

    return True, f'Рассылка выполнена. Успешно: {success_count}, с ошибкой: {error_count}.'
