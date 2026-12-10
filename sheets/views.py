from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .models import DnDCharacter, VampireCharacter


def home_view(request):
    return render(request, 'home.html')


@login_required(login_url='/admin/')
def dashboard_view(request):
    dnd_sheets = DnDCharacter.objects.filter(user=request.user).order_by('-id')
    vampire_sheets = VampireCharacter.objects.filter(user=request.user).order_by('-id')
    return render(request, 'dashboard.html', {
        'dnd_sheets': dnd_sheets,
        'vampire_sheets': vampire_sheets,
    })