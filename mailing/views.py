from django.conf import settings
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy, reverse
from django.utils import timezone
from django.views import View
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, TemplateView

from mailing.forms import RecipientForm, MessageForm, MailingForm
from mailing.models import Recipient, Message, Mailing, MailingAttempt
from mailing.services import send_mailing


def is_manager(user):
    """Проверка, является ли пользователь менеджером сервиса"""
    return user.is_authenticated and (
        user.has_perm('mailing.can_disable_mailing') or user.groups.filter(name='Менеджер').exists()
    )


class OwnerRequiredMixin(UserPassesTestMixin):
    """Разрешает редактирование и удаление только владельцу объекта"""
    def test_func(self):
        obj = self.get_object()
        return obj.owner == self.request.user


# ================= ГЛАВНАЯ СТРАНИЦА =================

class HomeView(TemplateView):
    """Главная страница со статистикой сервиса и пользователя"""
    template_name = 'mailing/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        now = timezone.now()

        # Кешируем общую статистику главной страницы (Задание 6 и 10)
        stats = cache.get('home_page_stats') if getattr(settings, 'CACHE_ENABLED', False) else None
        if stats is None:
            total_mailings = Mailing.objects.count()
            active_mailings = Mailing.objects.filter(
                is_active=True,
                start_time__lte=now,
                end_time__gte=now,
            ).count()
            unique_recipients = Recipient.objects.values('email').distinct().count()

            stats = {
                'total_mailings': total_mailings,
                'active_mailings': active_mailings,
                'unique_recipients': unique_recipients,
            }
            if getattr(settings, 'CACHE_ENABLED', False):
                cache.set('home_page_stats', stats, 60)

        context.update(stats)

        # Персональная статистика для авторизованного пользователя (Задание 8)
        if self.request.user.is_authenticated:
            user_attempts = MailingAttempt.objects.filter(mailing__owner=self.request.user)
            success_attempts = user_attempts.filter(status=MailingAttempt.STATUS_SUCCESS).count()
            failed_attempts = user_attempts.filter(status=MailingAttempt.STATUS_FAILED).count()
            context['user_success_attempts'] = success_attempts
            context['user_failed_attempts'] = failed_attempts
            context['user_sent_messages'] = success_attempts

        return context


# ================= ПОЛУЧАТЕЛИ РАССЫЛКИ (КЛИЕНТЫ) =================

class RecipientListView(LoginRequiredMixin, ListView):
    model = Recipient
    context_object_name = 'recipients'

    def get_queryset(self):
        user = self.request.user
        if is_manager(user) or user.is_superuser:
            return Recipient.objects.all()
        return Recipient.objects.filter(owner=user)


class RecipientDetailView(LoginRequiredMixin, UserPassesTestMixin, DetailView):
    model = Recipient
    context_object_name = 'recipient'

    def test_func(self):
        obj = self.get_object()
        user = self.request.user
        return obj.owner == user or is_manager(user) or user.is_superuser


class RecipientCreateView(LoginRequiredMixin, CreateView):
    model = Recipient
    form_class = RecipientForm
    success_url = reverse_lazy('mailing:recipient_list')

    def form_valid(self, form):
        form.instance.owner = self.request.user
        cache.delete('home_page_stats')
        return super().form_valid(form)


class RecipientUpdateView(LoginRequiredMixin, OwnerRequiredMixin, UpdateView):
    model = Recipient
    form_class = RecipientForm
    success_url = reverse_lazy('mailing:recipient_list')


class RecipientDeleteView(LoginRequiredMixin, OwnerRequiredMixin, DeleteView):
    model = Recipient
    success_url = reverse_lazy('mailing:recipient_list')

    def form_valid(self, form):
        cache.delete('home_page_stats')
        return super().form_valid(form)


# ================= СООБЩЕНИЯ =================

class MessageListView(LoginRequiredMixin, ListView):
    model = Message
    context_object_name = 'messages_list'

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            return Message.objects.all()
        return Message.objects.filter(owner=user)


class MessageDetailView(LoginRequiredMixin, OwnerRequiredMixin, DetailView):
    model = Message
    context_object_name = 'message_obj'


class MessageCreateView(LoginRequiredMixin, CreateView):
    model = Message
    form_class = MessageForm
    success_url = reverse_lazy('mailing:message_list')

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class MessageUpdateView(LoginRequiredMixin, OwnerRequiredMixin, UpdateView):
    model = Message
    form_class = MessageForm
    success_url = reverse_lazy('mailing:message_list')


class MessageDeleteView(LoginRequiredMixin, OwnerRequiredMixin, DeleteView):
    model = Message
    success_url = reverse_lazy('mailing:message_list')


# ================= РАССЫЛКИ =================

class MailingListView(LoginRequiredMixin, ListView):
    model = Mailing
    context_object_name = 'mailings'

    def get_queryset(self):
        user = self.request.user
        if is_manager(user) or user.is_superuser:
            return Mailing.objects.all()
        return Mailing.objects.filter(owner=user)


class MailingDetailView(LoginRequiredMixin, UserPassesTestMixin, DetailView):
    model = Mailing
    context_object_name = 'mailing'

    def test_func(self):
        obj = self.get_object()
        user = self.request.user
        return obj.owner == user or is_manager(user) or user.is_superuser


class MailingCreateView(LoginRequiredMixin, CreateView):
    model = Mailing
    form_class = MailingForm
    success_url = reverse_lazy('mailing:mailing_list')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.owner = self.request.user
        cache.delete('home_page_stats')
        return super().form_valid(form)


class MailingUpdateView(LoginRequiredMixin, OwnerRequiredMixin, UpdateView):
    model = Mailing
    form_class = MailingForm

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_success_url(self):
        return reverse('mailing:mailing_detail', args=[self.object.pk])


class MailingDeleteView(LoginRequiredMixin, OwnerRequiredMixin, DeleteView):
    model = Mailing
    success_url = reverse_lazy('mailing:mailing_list')

    def form_valid(self, form):
        cache.delete('home_page_stats')
        return super().form_valid(form)


class SendMailingView(LoginRequiredMixin, View):
    """Запуск рассылки по требованию из интерфейса пользователя"""
    def post(self, request, pk):
        mailing = get_object_or_404(Mailing, pk=pk)
        if mailing.owner != request.user and not request.user.is_superuser:
            raise PermissionDenied

        ok, msg = send_mailing(mailing)
        if ok:
            messages.success(request, msg)
        else:
            messages.error(request, msg)
        return redirect('mailing:mailing_detail', pk=mailing.pk)


class ToggleMailingActiveView(LoginRequiredMixin, View):
    """Отключение / включение рассылки менеджером"""
    def post(self, request, pk):
        if not (is_manager(request.user) or request.user.is_superuser):
            raise PermissionDenied
        mailing = get_object_or_404(Mailing, pk=pk)
        mailing.is_active = not mailing.is_active
        mailing.save(update_fields=['is_active'])
        cache.delete('home_page_stats')
        status_text = 'включена' if mailing.is_active else 'отключена'
        messages.info(request, f'Рассылка #{mailing.pk} {status_text}.')
        return redirect('mailing:mailing_list')


# ================= ПОПЫТКИ РАССЫЛОК =================

class MailingAttemptListView(LoginRequiredMixin, ListView):
    model = MailingAttempt
    template_name = 'mailing/mailing_attempt_list.html'
    context_object_name = 'attempts'

    def get_queryset(self):
        user = self.request.user
        if is_manager(user) or user.is_superuser:
            return MailingAttempt.objects.all()
        return MailingAttempt.objects.filter(mailing__owner=user)
