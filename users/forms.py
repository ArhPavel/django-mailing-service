from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from users.models import CustomUser


class UserRegisterForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = ('email', 'avatar', 'telephone', 'country', 'password1', 'password2')

    def clean_username(self):
        # Отключаем проверку стандартного поля username из UserCreationForm
        return None


class UserProfileForm(UserChangeForm):
    password = None

    class Meta:
        model = CustomUser
        fields = ('email', 'first_name', 'last_name', 'avatar', 'telephone', 'country')
