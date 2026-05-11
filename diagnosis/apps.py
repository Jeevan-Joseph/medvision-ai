from django.apps import AppConfig
import os


class DiagnosisConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'diagnosis'

    def ready(self):
        # Prevent double loading on Windows (reloader spawns a second process)
        if os.environ.get('RUN_MAIN') != 'true':
            return

        import threading

        def preload():
            try:
                from diagnosis.llm_engine import get_engine
                engine = get_engine()
                engine.load()
            except Exception as e:
                import logging
                logging.getLogger(__name__).warning(f"Model preload failed: {e}")

        t = threading.Thread(target=preload, daemon=True)
        t.start()