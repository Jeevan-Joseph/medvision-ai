from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Patient
from .forms import PatientForm
from accounts.models import AuditLog
from accounts.views import get_client_ip


@login_required
def patient_list(request):
    query = request.GET.get('q', '')
    patients = Patient.objects.all()
    if query:
        patients = patients.filter(
            first_name__icontains=query
        ) | patients.filter(last_name__icontains=query)
    return render(request, 'patients/list.html', {'patients': patients, 'query': query})


@login_required
def patient_create(request):
    form = PatientForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        patient = form.save(commit=False)
        patient.registered_by = request.user
        patient.save()
        AuditLog.objects.create(
            user=request.user,
            action=AuditLog.ACTION_VIEW,
            description=f"Registered new patient: {patient.full_name}",
            ip_address=get_client_ip(request)
        )
        messages.success(request, f'Patient {patient.full_name} registered successfully.')
        return redirect('patient_detail', pk=patient.pk)
    return render(request, 'patients/form.html', {'form': form, 'title': 'Register New Patient'})


@login_required
def patient_detail(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    AuditLog.objects.create(
        user=request.user,
        action=AuditLog.ACTION_VIEW,
        description=f"Viewed patient record: {patient.full_name}",
        ip_address=get_client_ip(request)
    )
    return render(request, 'patients/detail.html', {'patient': patient})


@login_required
def patient_edit(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    form = PatientForm(request.POST or None, instance=patient)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Patient record updated.')
        return redirect('patient_detail', pk=pk)
    return render(request, 'patients/form.html', {'form': form, 'title': 'Edit Patient', 'patient': patient})
