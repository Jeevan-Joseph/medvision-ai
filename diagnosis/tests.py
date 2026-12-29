import shutil
import tempfile
from io import BytesIO
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from PIL import Image

from accounts.models import User
from imaging.models import MedicalImage
from patients.models import Patient
from .models import Diagnosis
from .views import sanitize_result


class SanitizeResultTests(SimpleTestCase):
    def check(self, field, raw, expected):
        with self.subTest(field=field, raw=raw):
            self.assertEqual(sanitize_result({field: raw})[field], expected)

    def test_severity(self):
        self.check('severity', 'Severe', 'severe')
        self.check('severity', 'mild severity', 'mild')
        self.check('severity', 'moderate to severe', 'severe')
        self.check('severity', 'abnormal', 'unknown')
        self.check('severity', 'not normal', 'unknown')
        self.check('severity', None, 'unknown')

    def test_confidence(self):
        self.check('confidence', 'high confidence', 'high')
        self.check('confidence', 'medium to high', 'medium')
        self.check('confidence', 'not high', 'low')
        self.check('confidence', None, 'low')


class RunDiagnosisTests(TestCase):
    def setUp(self):
        media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, media, ignore_errors=True)
        override = override_settings(MEDIA_ROOT=media)
        override.enable()
        self.addCleanup(override.disable)

        self.client.force_login(User.objects.create_user('doc', password='test-pass'))
        patient = Patient.objects.create(
            first_name='Test', last_name='Patient', date_of_birth='1990-01-01', gender='O'
        )
        png = BytesIO()
        Image.new('L', (32, 32)).save(png, 'PNG')
        self.image = MedicalImage.objects.create(
            patient=patient, modality='chest_xray',
            image_file=SimpleUploadedFile('x.png', png.getvalue(), 'image/png'),
        )

    def run_with(self, result, url_name):
        with patch('diagnosis.llm_engine.get_engine') as get_engine:
            get_engine.return_value.analyze.return_value = result
            response = self.client.post(reverse(url_name, args=[self.image.pk]))
        self.image.refresh_from_db()
        return response

    def test_failed_ai_call_can_be_retried(self):
        failed = {'error': True, 'primary_diagnosis': 'Analysis failed', 'raw_output': 'offline'}
        self.run_with(failed, 'run_diagnosis')
        self.assertEqual(self.image.status, MedicalImage.STATUS_FAILED)
        self.assertEqual(Diagnosis.objects.count(), 0)
        page = self.client.get(reverse('image_detail', args=[self.image.pk]))
        self.assertContains(page, 'Run AI Diagnosis')

    def test_failed_ai_call_through_api(self):
        response = self.run_with({'error': True, 'raw_output': 'offline'}, 'api_run_diagnosis')
        self.assertEqual(response.status_code, 500)
        self.assertEqual(self.image.status, MedicalImage.STATUS_FAILED)
        self.assertEqual(Diagnosis.objects.count(), 0)

    def test_successful_run_is_saved(self):
        ok = {'primary_diagnosis': 'Test result', 'findings': 'x', 'confidence': 'high', 'severity': 'mild'}
        self.run_with(ok, 'run_diagnosis')
        self.assertEqual(self.image.status, MedicalImage.STATUS_DONE)
        self.assertEqual(Diagnosis.objects.get().severity, 'mild')
