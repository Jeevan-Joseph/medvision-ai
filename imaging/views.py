from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import MedicalImage
from .forms import ImageUploadForm
from patients.models import Patient
from accounts.models import AuditLog
from accounts.views import get_client_ip


@login_required
def upload_image(request, patient_pk):
    patient = get_object_or_404(Patient, pk=patient_pk)
    form = ImageUploadForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        image = form.save(commit=False)
        image.patient = patient
        image.uploaded_by = request.user
        image.save()
        AuditLog.objects.create(
            user=request.user,
            action=AuditLog.ACTION_UPLOAD,
            description=f"Uploaded {image.get_modality_display()} for {patient.full_name}",
            ip_address=get_client_ip(request)
        )
        messages.success(request, 'Image uploaded successfully. You can now run diagnosis.')
        return redirect('image_detail', pk=image.pk)
    return render(request, 'imaging/upload.html', {'form': form, 'patient': patient})


@login_required
def image_detail(request, pk):
    image = get_object_or_404(MedicalImage, pk=pk)
    diagnoses = image.diagnoses.order_by('-created_at')
    return render(request, 'imaging/detail.html', {'image': image, 'diagnoses': diagnoses})


@login_required
def image_list(request):
    images = MedicalImage.objects.select_related('patient', 'uploaded_by').all()
    modality_filter = request.GET.get('modality', '')
    status_filter = request.GET.get('status', '')
    if modality_filter:
        images = images.filter(modality=modality_filter)
    if status_filter:
        images = images.filter(status=status_filter)
    return render(request, 'imaging/list.html', {
        'images': images,
        'modality_choices': MedicalImage.MODALITY_CHOICES,
        'status_choices': MedicalImage.STATUS_CHOICES,
        'modality_filter': modality_filter,
        'status_filter': status_filter,
    })
