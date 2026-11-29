from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import User


class StudentRegistrationForm(UserCreationForm):

    email = forms.EmailField(required=True)

    student_id = forms.CharField(
        max_length=30,
        required=True
    )

    phone = forms.CharField(
        max_length=15,
        required=False
    )

    class Meta:
        model = User

        fields = [
            'username',
            'first_name',
            'last_name',
            'email',
            'student_id',
            'phone',
        ]

    def save(self, commit=True):
        user = super().save(commit=False)

        user.role = User.Role.CUSTOMER

        if commit:
            user.save()

        return user