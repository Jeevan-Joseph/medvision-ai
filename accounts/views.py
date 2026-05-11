from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count
from .models import User, AuditLog
from .forms import LoginForm, RegisterForm
from patients.models import Patient
from imaging.models import MedicalImage
from diagnosis.models import Diagnosis


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = LoginForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = authenticate(
            request,
            username=form.cleaned_data['username'],
            password=form.cleaned_data['password']
        )
        if user:
            login(request, user)
            AuditLog.objects.create(
                user=user,
                action=AuditLog.ACTION_LOGIN,
                description=f"User logged in",
                ip_address=get_client_ip(request)
            )
            return redirect('dashboard')
        messages.error(request, 'Invalid username or password.')
    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    if request.user.is_authenticated:
        AuditLog.objects.create(
            user=request.user,
            action=AuditLog.ACTION_LOGOUT,
            description="User logged out",
            ip_address=get_client_ip(request)
        )
    logout(request)
    return redirect('login')


@login_required
def dashboard_view(request):
    user = request.user
    context = {
        'total_patients': Patient.objects.count(),
        'total_images': MedicalImage.objects.count(),
        'total_diagnoses': Diagnosis.objects.count(),
        'recent_diagnoses': Diagnosis.objects.select_related(
            'patient', 'image', 'reviewed_by'
        ).order_by('-created_at')[:5],
        'recent_patients': Patient.objects.order_by('-created_at')[:5],
        'modality_stats': MedicalImage.objects.values('modality').annotate(count=Count('id')),
        'severity_stats': Diagnosis.objects.values('severity').annotate(count=Count('id')),
    }
    if user.is_admin():
        context['total_users'] = User.objects.count()
        context['recent_logs'] = AuditLog.objects.select_related('user').order_by('-timestamp')[:10]
    return render(request, 'accounts/dashboard.html', context)


@login_required
def profile_view(request):
    return render(request, 'accounts/profile.html', {'user': request.user})


def register_view(request):
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        messages.success(request, f'Account created for {user.username}.')
        return redirect('login')
    return render(request, 'accounts/register.html', {'form': form})


def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0]
    return request.META.get('REMOTE_ADDR')
