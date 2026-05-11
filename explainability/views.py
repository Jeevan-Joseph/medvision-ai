from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from diagnosis.models import Diagnosis
from .models import Heatmap
from .attention import generate_attention_heatmap


@login_required
def generate_heatmap_view(request, diagnosis_pk):
    diagnosis = get_object_or_404(Diagnosis, pk=diagnosis_pk)

    if request.method != 'POST':
        return redirect('diagnosis_detail', pk=diagnosis_pk)

    # Check if heatmap already exists
    existing = Heatmap.objects.filter(diagnosis=diagnosis).first()
    if existing:
        messages.info(request, 'Heatmap already generated.')
        return redirect('diagnosis_detail', pk=diagnosis_pk)

    heatmap_path = generate_attention_heatmap(diagnosis)
    if heatmap_path:
        Heatmap.objects.create(
            diagnosis=diagnosis,
            heatmap_image=heatmap_path,
            method='vlm_attention'
        )
        messages.success(request, 'Attention heatmap generated successfully.')
    else:
        messages.error(request, 'Heatmap generation failed. Check logs.')

    return redirect('diagnosis_detail', pk=diagnosis_pk)
