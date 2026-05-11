"""
Custom runserver command that preloads the LLM model before starting Django.
Usage: python manage.py runserver_with_model

This keeps the model in memory for the entire server lifetime.
"""

from django.core.management.commands.runserver import Command as RunserverCommand
import logging

logger = logging.getLogger(__name__)


class Command(RunserverCommand):
    help = 'Starts the dev server with LLM model preloaded in memory'

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING(
            '\n[MedVision] Loading LLM model into GPU memory...\n'
            'This takes 30-60 seconds. Model stays loaded for all requests.\n'
        ))
        try:
            from diagnosis.llm_engine import get_engine
            engine = get_engine()
            engine.load()

            import torch
            if torch.cuda.is_available():
                used = torch.cuda.memory_allocated() / 1024 ** 3
                total = torch.cuda.get_device_properties(0).total_memory / 1024 ** 3
                self.stdout.write(self.style.SUCCESS(
                    f'[MedVision] Model loaded! VRAM: {used:.2f}GB / {total:.2f}GB\n'
                    f'[MedVision] Starting server — each diagnosis will take ~15-30 seconds\n'
                ))
            else:
                self.stdout.write(self.style.SUCCESS(
                    '[MedVision] Model loaded on CPU. Each diagnosis will take 5-15 minutes.\n'
                ))
        except Exception as e:
            self.stdout.write(self.style.ERROR(
                f'[MedVision] Model preload failed: {e}\n'
                f'[MedVision] Server will start but model loads on first request.\n'
            ))

        # Start the actual runserver
        super().handle(*args, **options)
