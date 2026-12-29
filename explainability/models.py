from django.db import models
from diagnosis.models import Diagnosis


class Heatmap(models.Model):
    diagnosis = models.OneToOneField(Diagnosis, on_delete=models.CASCADE, related_name='heatmap')
    heatmap_image = models.ImageField(upload_to='heatmaps/%Y/%m/%d/')
    method = models.CharField(max_length=50, default='opencv_saliency')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Heatmap for diagnosis #{self.diagnosis.pk}"

    class Meta:
        db_table = 'heatmaps'
