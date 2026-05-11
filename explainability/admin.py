from django.contrib import admin
from .models import Heatmap


@admin.register(Heatmap)
class HeatmapAdmin(admin.ModelAdmin):
    list_display = ['diagnosis', 'method', 'created_at']
    readonly_fields = ['created_at']
