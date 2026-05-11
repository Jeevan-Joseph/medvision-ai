from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_ADMIN = 'admin'
    ROLE_DOCTOR = 'doctor'
    ROLE_RADIOLOGIST = 'radiologist'

    ROLE_CHOICES = [
        (ROLE_ADMIN, 'Admin'),
        (ROLE_DOCTOR, 'Doctor'),
        (ROLE_RADIOLOGIST, 'Radiologist'),
    ]

    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_DOCTOR)
    phone = models.CharField(max_length=15, blank=True)
    specialization = models.CharField(max_length=100, blank=True)
    profile_picture = models.ImageField(upload_to='profiles/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def is_admin(self):
        return self.role == self.ROLE_ADMIN

    def is_doctor(self):
        return self.role == self.ROLE_DOCTOR

    def is_radiologist(self):
        return self.role == self.ROLE_RADIOLOGIST

    def __str__(self):
        return f"{self.get_full_name()} ({self.role})"

    class Meta:
        db_table = 'users'
        verbose_name = 'User'
        verbose_name_plural = 'Users'


class AuditLog(models.Model):
    ACTION_LOGIN = 'login'
    ACTION_LOGOUT = 'logout'
    ACTION_UPLOAD = 'upload'
    ACTION_DIAGNOSE = 'diagnose'
    ACTION_ANNOTATE = 'annotate'
    ACTION_VIEW = 'view'

    ACTION_CHOICES = [
        (ACTION_LOGIN, 'Login'),
        (ACTION_LOGOUT, 'Logout'),
        (ACTION_UPLOAD, 'Image Upload'),
        (ACTION_DIAGNOSE, 'Diagnosis Run'),
        (ACTION_ANNOTATE, 'Annotation Added'),
        (ACTION_VIEW, 'Record Viewed'),
    ]

    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=30, choices=ACTION_CHOICES)
    description = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} - {self.action} at {self.timestamp}"

    class Meta:
        db_table = 'audit_logs'
        ordering = ['-timestamp']
