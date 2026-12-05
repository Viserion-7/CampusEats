
from django import forms
from .models import MenuItem, MenuCategory


class MenuItemForm(forms.ModelForm):
    category = forms.ModelChoiceField(
        queryset=MenuCategory.objects.none(),
        required=False,
        empty_label="Select an existing category",
        label="Existing Category"
    )

    new_category = forms.CharField(
        max_length=100,
        required=False,
        label="Or Create New Category",
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g. Beverages, Snacks, Main Course'
        })
    )

    initial_stock = forms.IntegerField(
        min_value=0,
        initial=100,
        label="Initial Stock"
    )

    daily_stock_quantity = forms.IntegerField(
        min_value=0,
        initial=100,
        label="Daily Opening Stock"
    )

    class Meta:
        model = MenuItem
        fields = [
            'name',
            'description',
            'price',
        ]

        widgets = {
            'name': forms.TextInput(attrs={
            }),
            'description': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'Describe the menu item'
            }),
            'price': forms.NumberInput(attrs={
                'min': '0',
                'step': '0.01',
                'placeholder': 'Enter price'
            }),
        }

    def __init__(self, *args, restaurant=None, **kwargs):
        super().__init__(*args, **kwargs)

        if restaurant:
            self.fields['category'].queryset = (
                MenuCategory.objects.filter(
                    restaurant=restaurant
                ).order_by('name')
            )

    def clean(self):
        cleaned_data = super().clean()

        category = cleaned_data.get('category')
        new_category = cleaned_data.get('new_category')

        if category and new_category:
            raise forms.ValidationError(
                "Select an existing category OR create a new one, not both."
            )

        return cleaned_data


class MenuItemEditForm(forms.ModelForm):
    category = forms.ModelChoiceField(
        queryset=MenuCategory.objects.none(),
        required=False,
        empty_label="Select an existing category",
        label="Existing Category"
    )

    new_category = forms.CharField(
        max_length=100,
        required=False,
        label="Or Create New Category",
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g. Beverages, Snacks, Main Course'
        })
    )

    class Meta:
        model = MenuItem
        fields = [
            'name',
            'description',
            'price',
            'category',
        ]

        widgets = {
            'name': forms.TextInput(attrs={
                'placeholder': 'Enter item name'
            }),
            'description': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'Describe the menu item'
            }),
            'price': forms.NumberInput(attrs={
                'min': '0',
                'step': '0.01'
            }),
        }

    def __init__(self, *args, restaurant=None, **kwargs):
        super().__init__(*args, **kwargs)

        if restaurant:
            self.fields['category'].queryset = (
                MenuCategory.objects.filter(
                    restaurant=restaurant
                ).order_by('name')
            )

    def clean(self):
        cleaned_data = super().clean()

        if (
            cleaned_data.get('category')
            and cleaned_data.get('new_category', '').strip()
        ):
            raise forms.ValidationError(
                "Select an existing category OR create a new one, not both."
            )

        return cleaned_data
