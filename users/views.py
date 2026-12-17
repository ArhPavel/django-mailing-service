import secrets
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied
from django.core.mail import send_mail
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy, reverse
from django.views import View
from django.views.generic import CreateView, UpdateView, ListView

from users.forms import UserRegisterForm, UserProfileForm
from users.models import CustomUser

class RegisterView(CreateView):
    model = CustomUser
    form_class = UserRegisterForm
    template_name = 'users/register.html'
    success_url = reverse_lazy('users:login')

    def form_valid(self, form):
        user = form.save(commit=False)
        user.is_active = False
        token = secrets.token_hex(16)
        user.token = token
        user.save()

        host = self.request.get_host()
        url = f'http://{host}/users/email-confirm/{token}/'

        send_mail(
            subject='Подтверждение регистрации в сервисе рассылок',
            message=f'Здравствуйте! Перейдите по ссылке для активации аккаунта: {url}',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
        messages.info(self.request, 'На вашу почту отправлено письмо со ссылкой для подтверждения регистрации.')
        return redirect(self.success_url)

def email_verification(request, token):
    user = get_object_or_404(CustomUser, token=token)
    user.is_active = True
    user.token = None
    user.save()
    messages.success(request, 'Email успешно подтверждён! Теперь вы можете войти в систему.')
    return redirect(reverse('users:login'))

class ProfileView(LoginRequiredMixin, UpdateView):
    model = CustomUser
    form_class = UserProfileForm
    template_name = 'users/profile.html'
    success_url = reverse_lazy('users:profile')

    def get_object(self, queryset=None):
        return self.request.user

class ManagerRequiredMixin(UserPassesTestMixin):
    """Доступ только для менеджера или суперпользователя"""
    def test_func(self):
        user = self.request.user
        return user.is_superuser or user.has_perm('users.can_block_user') or user.groups.filter(name='Менеджер').exists()

class UserListView(LoginRequiredMixin, ManagerRequiredMixin, ListView):
    """Список всех пользователей сервиса для менеджера"""
    model = CustomUser
    template_name = 'users/user_list.html'
    context_object_name = 'users_list'

class ToggleUserActiveView(LoginRequiredMixin, ManagerRequiredMixin, View):
    """Блокировка / разблокировка пользователя менеджером"""
    def post(self, request, pk):
        target_user = get_object_or_404(CustomUser, pk=pk)
        if target_user.is_superuser or target_user == request.user:
            raise PermissionDenied
        target_user.is_active = not target_user.is_active
        target_user.save(update_fields=['is_active'])
        status = 'разблокирован' if target_user.is_active else 'заблокирован'
        messages.info(request, f'Пользователь {target_user.email} {status}.')
        return redirect('users:user_list')
