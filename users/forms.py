from django.contrib.auth.forms import UserCreationForm, UserChangeForm, AuthenticationForm, PasswordResetForm, SetPasswordForm
from mailing.forms import StyleFormMixin
from users.models import CustomUser

class UserRegisterForm(StyleFormMixin, UserCreationForm):
    class Meta:
        model = CustomUser
        fields = ('email', 'avatar', 'telephone', 'country', 'password1', 'password2')

    def clean_username(self):
        return None

class UserProfileForm(StyleFormMixin, UserChangeForm):
    password = None

    class Meta:
        model = CustomUser
        fields = ('email', 'first_name', 'last_name', 'avatar', 'telephone', 'country')

class UserLoginForm(StyleFormMixin, AuthenticationForm):
    pass

class UserPasswordResetForm(StyleFormMixin, PasswordResetForm):
    pass

class UserSetPasswordForm(StyleFormMixin, SetPasswordForm):
    pass
