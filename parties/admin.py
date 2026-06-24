from django.contrib import admin
from .models import Party


@admin.register(Party)
class PartyAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'role',
        'phone',
        'is_active',
    )

    search_fields = (
        'name',
        'phone',
        'email',
    )

    list_filter = (
        'role',
        'is_active',
    )