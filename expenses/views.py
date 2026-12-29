from django.shortcuts import (
    render,
    redirect,
    get_object_or_404
)

from django.contrib.auth.decorators import login_required

from .models import Category

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render



@login_required
def category_list(request):

    categories = Category.objects.filter(
        user=request.user
    ).order_by('name')

    return render(
        request,
        'expenses/category_list.html',
        {
            'active_tab': 'categories',
            'categories': categories
        }
    )





@login_required
def category_add(request):
    context = {
        'active_tab': 'categories',
    }

    if request.method == 'POST':
        name = (request.POST.get('name') or '').strip()
        context['name'] = name

        if not name:
            messages.error(request, 'Category name is required.')
            return render(request, 'expenses/category_add.html', context)

        exists = Category.objects.filter(
            user=request.user,
            name__iexact=name,
        ).exists()

        if exists:
            messages.warning(request, f'Category "{name}" already exists.')
            return render(request, 'expenses/category_add.html', context)

        try:
            with transaction.atomic():
                Category.objects.create(
                    user=request.user,
                    name=name,
                )
            messages.success(request, f'Category "{name}" added successfully.')
            return redirect('category_list')
        except IntegrityError:
            messages.warning(request, f'Category "{name}" already exists.')
            return render(request, 'expenses/category_add.html', context)

    return render(request, 'expenses/category_add.html', context)


@login_required
def category_edit(request, pk):

    category = get_object_or_404(
        Category,
        pk=pk,
        user=request.user
    )

    if request.method == 'POST':

        category.name = request.POST.get('name')


        category.save()

        return redirect('category_list')

    return render(
        request,
        'expenses/category_edit.html',
        {
            'active_tab': 'categories',
            'category': category
        }
    )


@login_required
def category_delete(request, pk):

    category = get_object_or_404(
        Category,
        pk=pk,
        user=request.user
    )

    category.delete()

    return redirect('category_list')