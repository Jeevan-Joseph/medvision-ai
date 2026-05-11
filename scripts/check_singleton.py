import django
import os
import sys

sys.path.insert(0, os.getcwd())
os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
django.setup()

from diagnosis.llm_engine import get_engine

e1 = get_engine()
e2 = get_engine()
print('Same instance:', e1 is e2)
print('Device:', e1.device)
print('Model already loaded:', e1.model is not None)

import torch
if torch.cuda.is_available():
    print('VRAM used:', round(torch.cuda.memory_allocated() / 1024**3, 2), 'GB')
    print('VRAM total:', round(torch.cuda.get_device_properties(0).total_memory / 1024**3, 2), 'GB')