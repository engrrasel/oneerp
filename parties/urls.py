from django.urls import path

from . import views

app_name = 'parties'

urlpatterns = [

    path(
        '',
        views.party_list,
        name='party_list'
    ),

    path(
        'add/',
        views.party_create,
        name='party_create'
    ),

    path(
        'quick-create/',
        views.quick_party_create,
        name='quick_party_create'
    ),

    path(
        '<int:pk>/',
        views.party_detail,
        name='party_detail'
    ),

    path(
        '<int:pk>/edit/',
        views.party_update,
        name='party_update'
    ),

    path(
        "delete/<int:pk>/",
        views.party_delete_view,
        name="party_delete"
    ),

    path(
        'transactions/<int:pk>/edit/',
        views.transaction_update,
        name='transaction_update'
    ),

    path(
        'transactions/<int:pk>/delete/',
        views.transaction_delete,
        name='transaction_delete'
    ),

    path(
        'transactions/<int:pk>/history/',
        views.transaction_history,
        name='transaction_history'
    ),

    path('lookup-phone/', views.party_lookup_by_phone, name='party_lookup_phone'),
]