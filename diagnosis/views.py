from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from .models import Diagnosis, RadiologistAnnotation
from .forms import DoctorReviewForm, RadiologistAnnotationForm
from imaging.models import MedicalImage
from accounts.models import AuditLog
from accounts.views import get_client_ip
import logging
import re

logger = logging.getLogger(__name__)

# Order matters: if the model names several values, the first match here wins,
# so we keep the lowest confidence and the highest severity.
VALID_CONFIDENCE = ('low', 'medium', 'high')
VALID_SEVERITY = ('critical', 'severe', 'moderate', 'mild', 'normal', 'unknown')
NEGATIONS = {'not', 'no', 'non', 'without'}


def _pick_value(raw, allowed, default):
    """Return the first allowed value found as a whole word in raw.

    Whole words only, so 'abnormal' does not match 'normal'. Negated text
    such as 'not normal' is ambiguous, so it returns the default.
    """
    words = set(re.findall(r'[a-z]+', str(raw).lower()))
    if words & NEGATIONS:
        return default
    return next((value for value in allowed if value in words), default)


def sanitize_result(result: dict) -> dict:
    """
    Normalize confidence and severity values from LLM output.
    The model sometimes returns verbose strings like 'high confidence'
    instead of just 'high'. This cleans them before saving to DB.
    """
    result['confidence'] = _pick_value(result.get('confidence'), VALID_CONFIDENCE, 'low')
    result['severity'] = _pick_value(result.get('severity'), VALID_SEVERITY, 'unknown')

    # Cap primary_diagnosis length
    if result.get('primary_diagnosis'):
        result['primary_diagnosis'] = str(result['primary_diagnosis'])[:254]

    # Ensure differential_diagnoses is always a list
    if not isinstance(result.get('differential_diagnoses'), list):
        raw = result.get('differential_diagnoses', '')
        if isinstance(raw, str) and raw:
            result['differential_diagnoses'] = [x.strip() for x in raw.split(',')]
        else:
            result['differential_diagnoses'] = []

    return result


@login_required
def run_diagnosis(request, image_pk):
    """Trigger LLM inference on a medical image."""
    image = get_object_or_404(MedicalImage, pk=image_pk)

    if request.method != 'POST':
        return redirect('image_detail', pk=image_pk)

    image.status = MedicalImage.STATUS_PROCESSING
    image.save()

    try:
        from .llm_engine import get_engine
        engine = get_engine()
        result = engine.analyze(
            image_path=image.image_file.path,
            modality=image.modality
        )

        if result.get('error'):
            raise RuntimeError(result.get('raw_output') or 'AI analysis failed')

        result = sanitize_result(result)

        diagnosis = Diagnosis.objects.create(
            patient=image.patient,
            image=image,
            model_used=result.get('model', 'llava-1.5-7b'),
            primary_diagnosis=result.get('primary_diagnosis', ''),
            findings=result.get('findings', ''),
            confidence=result.get('confidence', 'low'),
            severity=result.get('severity', 'unknown'),
            recommendation=result.get('recommendation', ''),
            reasoning=result.get('reasoning', ''),
            differential_diagnoses=result.get('differential_diagnoses', []),
            raw_output=result.get('raw_output', ''),
        )

        image.status = MedicalImage.STATUS_DONE
        image.save()

        AuditLog.objects.create(
            user=request.user,
            action=AuditLog.ACTION_DIAGNOSE,
            description=f"Ran diagnosis on image #{image.pk} — result: {diagnosis.primary_diagnosis}",
            ip_address=get_client_ip(request)
        )

        messages.success(request, f'Diagnosis complete: {diagnosis.primary_diagnosis}')
        return redirect('diagnosis_detail', pk=diagnosis.pk)

    except Exception as e:
        logger.error(f"Diagnosis failed for image {image_pk}: {e}")
        image.status = MedicalImage.STATUS_FAILED
        image.save()
        messages.error(request, f'Diagnosis failed: {str(e)}')
        return redirect('image_detail', pk=image_pk)


@login_required
def diagnosis_detail(request, pk):
    diagnosis = get_object_or_404(
        Diagnosis.objects.select_related('patient', 'image', 'reviewed_by'),
        pk=pk
    )
    annotations = diagnosis.annotations.select_related('radiologist').all()
    heatmap_url = None
    try:
        from explainability.models import Heatmap
        heatmap = Heatmap.objects.filter(diagnosis=diagnosis).first()
        if heatmap:
            heatmap_url = heatmap.heatmap_image.url
    except Exception:
        pass

    return render(request, 'diagnosis/detail.html', {
        'diagnosis': diagnosis,
        'annotations': annotations,
        'heatmap_url': heatmap_url,
    })


@login_required
def diagnosis_list(request):
    diagnoses = Diagnosis.objects.select_related('patient', 'image', 'reviewed_by').all()
    return render(request, 'diagnosis/list.html', {'diagnoses': diagnoses})


@login_required
def doctor_review(request, pk):
    """Doctor accepts/overrides AI diagnosis and adds notes."""
    diagnosis = get_object_or_404(Diagnosis, pk=pk)
    form = DoctorReviewForm(request.POST or None, instance=diagnosis)

    if request.method == 'POST' and form.is_valid():
        review = form.save(commit=False)
        review.reviewed_by = request.user
        review.reviewed_at = timezone.now()
        review.save()
        AuditLog.objects.create(
            user=request.user,
            action=AuditLog.ACTION_ANNOTATE,
            description=f"Doctor reviewed diagnosis #{diagnosis.pk}",
            ip_address=get_client_ip(request)
        )
        messages.success(request, 'Review saved successfully.')
        return redirect('diagnosis_detail', pk=pk)

    return render(request, 'diagnosis/review.html', {'form': form, 'diagnosis': diagnosis})


@login_required
def add_annotation(request, pk):
    """Radiologist adds annotation to diagnosis."""
    diagnosis = get_object_or_404(Diagnosis, pk=pk)
    form = RadiologistAnnotationForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        annotation = form.save(commit=False)
        annotation.diagnosis = diagnosis
        annotation.radiologist = request.user
        annotation.save()
        messages.success(request, 'Annotation added.')
        return redirect('diagnosis_detail', pk=pk)

    return render(request, 'diagnosis/annotate.html', {'form': form, 'diagnosis': diagnosis})