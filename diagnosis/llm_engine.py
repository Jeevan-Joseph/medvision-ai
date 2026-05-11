"""
Medical VLM Inference Engine
Supports two modes:
  - LOCAL: runs LLaVA on your machine GPU
  - COLAB: calls FastAPI server running on Google Colab (recommended for 4GB VRAM)

Set in .env:
  USE_COLAB=True
  COLAB_API_URL=https://xxxx.ngrok-free.app
"""

import os
import torch
import json
import re
import logging
import base64
import requests
from PIL import Image
from io import BytesIO

os.environ['PYTORCH_CUDA_ALLOC_CONF'] = 'expandable_segments:True'

logger = logging.getLogger(__name__)

MODALITY_PROMPTS = {
    "chest_xray": """You are an expert radiologist. Analyze this chest X-ray.
You MUST respond with ONLY a raw JSON object. No explanations, no markdown, no text before or after. Start your response with { and end with }.
{
  "findings": "detailed description of lungs, heart, mediastinum, bones, diaphragm",
  "primary_diagnosis": "single most likely diagnosis",
  "differential_diagnoses": ["second possibility", "third possibility"],
  "confidence": "high or medium or low",
  "severity": "normal or mild or moderate or severe or critical",
  "regions_of_concern": ["region1", "region2"],
  "lung_fields": "description of both lung fields",
  "heart_size": "normal or enlarged",
  "recommendation": "clinical action recommended",
  "reasoning": "step-by-step reasoning behind the primary diagnosis"
}""",

    "brain_mri": """You are a neuroradiologist. Analyze this brain MRI.
You MUST respond with ONLY a raw JSON object. No explanations, no markdown, no text before or after. Start your response with { and end with }.
{
  "findings": "detailed description of brain parenchyma, ventricles, white matter",
  "primary_diagnosis": "single most likely diagnosis",
  "differential_diagnoses": ["second possibility", "third possibility"],
  "confidence": "high or medium or low",
  "severity": "normal or mild or moderate or severe or critical",
  "tumor_present": false,
  "tumor_location": null,
  "tumor_size_estimate": null,
  "midline_shift": "present or absent",
  "edema": "present or absent",
  "recommendation": "clinical action recommended",
  "reasoning": "step-by-step radiological reasoning"
}""",

    "skin_lesion": """You are a dermatologist. Analyze this skin lesion using ABCDE criteria.
You MUST respond with ONLY a raw JSON object. No explanations, no markdown, no text before or after. Start your response with { and end with }.
{
  "findings": "detailed description of the lesion",
  "primary_diagnosis": "single most likely diagnosis",
  "differential_diagnoses": ["second possibility", "third possibility"],
  "confidence": "high or medium or low",
  "severity": "normal or mild or moderate or severe or critical",
  "abcde": {
    "asymmetry": "symmetric or asymmetric",
    "border": "regular or irregular or poorly-defined",
    "color": "uniform or variegated or multiple-colors",
    "diameter": "less than 6mm or greater than 6mm",
    "evolution": "cannot assess from image"
  },
  "malignancy_risk": "low or medium or high",
  "recommendation": "clinical action recommended",
  "reasoning": "detailed dermatological reasoning"
}"""
}


# ─────────────────────────────────────────────
#  COLAB MODE — calls remote FastAPI server
# ─────────────────────────────────────────────

class ColabVLMEngine:
    """Calls LLaVA running on Google Colab via ngrok tunnel."""

    def __init__(self, api_url: str):
        self.api_url = api_url.rstrip('/')
        logger.info(f"ColabVLMEngine initialized. API: {self.api_url}")

    def load(self):
        """Check Colab server is reachable."""
        try:
            resp = requests.get(f"{self.api_url}/health", timeout=10)
            data = resp.json()
            logger.info(f"Colab server OK. VRAM used: {data.get('vram_gb')} GB")
        except Exception as e:
            logger.warning(f"Colab health check failed: {e}. Will retry on first request.")

    def analyze(self, image_path: str, modality: str) -> dict:
        try:
            # Read and encode image as base64
            with open(image_path, 'rb') as f:
                image_b64 = base64.b64encode(f.read()).decode('utf-8')

            payload = {
                "image_base64": image_b64,
                "modality": modality
            }

            logger.info(f"Sending image to Colab API ({modality})...")
            resp = requests.post(
                f"{self.api_url}/diagnose",
                json=payload,
                timeout=600  # 2 min timeout
            )
            resp.raise_for_status()
            data = resp.json()

            if not data.get('success'):
                return self._error_result(modality, data.get('error', 'Unknown Colab error'))

            result = data['result']
            result['modality'] = modality
            return result

        except requests.exceptions.ConnectionError:
            return self._error_result(modality, "Cannot connect to Colab server. Is the notebook running?")
        except requests.exceptions.Timeout:
            return self._error_result(modality, "Colab request timed out. Try again.")
        except Exception as e:
            logger.error(f"Colab inference error: {e}")
            return self._error_result(modality, str(e))

    def _error_result(self, modality, error_msg):
        return {
            'modality': modality,
            'primary_diagnosis': 'Analysis failed',
            'findings': f'Error: {error_msg}',
            'confidence': 'low',
            'severity': 'unknown',
            'recommendation': 'Check Colab server connection',
            'reasoning': '',
            'differential_diagnoses': [],
            'model': 'llava-colab',
            'raw_output': error_msg,
            'error': True,
        }


# ─────────────────────────────────────────────
#  LOCAL MODE — runs LLaVA on your GPU
# ─────────────────────────────────────────────

class LocalVLMEngine:
    """Runs LLaVA locally on your GPU. Singleton — loads once."""

    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, model_path: str = None, device: str = 'auto'):
        if self._initialized:
            return
        self.model_path = model_path or 'models/llava_main'
        self.device = 'cuda' if (device == 'auto' and torch.cuda.is_available()) else device
        self.model = None
        self.processor = None
        self._initialized = True

    def load(self):
        if self.model is not None:
            return

        logger.info(f"Loading LLaVA locally from {self.model_path} on {self.device}...")

        from transformers import AutoProcessor, LlavaNextForConditionalGeneration, BitsAndBytesConfig

        self.processor = AutoProcessor.from_pretrained(self.model_path)

        load_kwargs = {
            'torch_dtype': torch.float16 if self.device == 'cuda' else torch.float32,
            'low_cpu_mem_usage': True,
        }

        if self.device == 'cuda':
            load_kwargs['quantization_config'] = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_compute_dtype=torch.float16,
                bnb_4bit_use_double_quant=True,
                bnb_4bit_quant_type='nf4',
            )

        self.model = LlavaNextForConditionalGeneration.from_pretrained(
            self.model_path, **load_kwargs
        )
        if self.device == 'cpu':
            self.model = self.model.to(self.device)

        self.model.eval()

        if self.device == 'cuda':
            torch.cuda.empty_cache()
            used = torch.cuda.memory_allocated() / 1024 ** 3
            logger.info(f"LLaVA loaded. VRAM: {used:.2f} GB / 4.00 GB")
        else:
            logger.info("LLaVA loaded on CPU.")

    def analyze(self, image_path: str, modality: str) -> dict:
        if self.model is None:
            self.load()

        if self.device == 'cuda':
            torch.cuda.empty_cache()

        try:
            image = Image.open(image_path).convert('RGB')
        except Exception as e:
            return self._error_result(modality, f"Could not open image: {e}")

        prompt_text = MODALITY_PROMPTS.get(modality, MODALITY_PROMPTS['chest_xray'])
        conversation = [
            {"role": "user", "content": [
                {"type": "image"},
                {"type": "text", "text": prompt_text}
            ]}
        ]

        try:
            prompt = self.processor.apply_chat_template(conversation, add_generation_prompt=True)
            inputs = self.processor(images=image, text=prompt, return_tensors='pt').to(self.device)

            with torch.no_grad():
                output = self.model.generate(
                    **inputs,
                    max_new_tokens=512,
                    temperature=0.1,
                    do_sample=True,
                    pad_token_id=self.processor.tokenizer.eos_token_id
                )

            response_text = self.processor.tokenizer.decode(
                output[0][inputs['input_ids'].shape[1]:],
                skip_special_tokens=True
            )

            del inputs, output
            if self.device == 'cuda':
                torch.cuda.empty_cache()

            result = self._parse_json(response_text)
            result['modality'] = modality
            result['model'] = 'llava-1.5-7b-local'
            result['raw_output'] = response_text
            return result

        except Exception as e:
            logger.error(f"Inference error: {e}")
            if self.device == 'cuda':
                torch.cuda.empty_cache()
            return self._error_result(modality, str(e))

    def _parse_json(self, text: str) -> dict:
        json_match = re.search(r'\{[\s\S]*\}', text)
        if json_match:
            try:
                return json.loads(json_match.group())
            except Exception:
                pass
        try:
            cleaned = text.strip()
            if '```json' in cleaned:
                cleaned = cleaned.split('```json')[1].split('```')[0].strip()
            elif '```' in cleaned:
                cleaned = cleaned.split('```')[1].split('```')[0].strip()
            return json.loads(cleaned)
        except Exception:
            pass
        return {
            'primary_diagnosis': self._extract(text, 'primary_diagnosis') or 'See findings',
            'findings': self._extract(text, 'findings') or text[:500],
            'confidence': 'low',
            'severity': 'unknown',
            'recommendation': self._extract(text, 'recommendation') or 'Manual review required',
            'reasoning': self._extract(text, 'reasoning') or '',
            'differential_diagnoses': [],
            'parse_error': True,
        }

    def _extract(self, text: str, key: str) -> str:
        match = re.search(rf'"{key}"\s*:\s*"([^"]*)"', text)
        return match.group(1) if match else ''

    def _error_result(self, modality, error_msg):
        return {
            'modality': modality,
            'primary_diagnosis': 'Analysis failed',
            'findings': f'Error: {error_msg}',
            'confidence': 'low',
            'severity': 'unknown',
            'recommendation': 'Please retry',
            'reasoning': '',
            'differential_diagnoses': [],
            'model': 'llava-1.5-7b-local',
            'raw_output': error_msg,
            'error': True,
        }


# ─────────────────────────────────────────────
#  FACTORY — returns correct engine from .env
# ─────────────────────────────────────────────

_engine = None


def get_engine():
    """
    Returns ColabVLMEngine if USE_COLAB=True in .env,
    otherwise returns LocalVLMEngine.
    """
    global _engine
    if _engine is not None:
        return _engine

    from django.conf import settings

    use_colab = getattr(settings, 'USE_COLAB', False)
    colab_url = getattr(settings, 'COLAB_API_URL', '')

    if use_colab and colab_url:
        logger.info("Using COLAB mode for inference.")
        _engine = ColabVLMEngine(api_url=colab_url)
    else:
        logger.info("Using LOCAL mode for inference.")
        _engine = LocalVLMEngine(
            model_path=getattr(settings, 'LLM_MODEL_PATH', 'models/llava_main'),
            device=getattr(settings, 'LLM_DEVICE', 'auto'),
        )

    return _engine