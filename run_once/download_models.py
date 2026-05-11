"""
Run this ONCE to download all required models from HuggingFace.
Usage: python run_once/download_models.py

Requirements:
    pip install huggingface_hub
    huggingface-cli login   (if using gated models)
"""

import os
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from huggingface_hub import snapshot_download, hf_hub_download


def download_llava():
    print("\n[1/2] Downloading LLaVA-1.5-7B (primary diagnosis model)...")
    print("      Size: ~14GB (4-bit quantized at runtime = ~4GB VRAM)")
    snapshot_download(
        repo_id="llava-hf/llava-v1.6-mistral-7b-hf",
        local_dir="models/llava_main",
        ignore_patterns=["*.msgpack", "*.h5", "flax_model*", "tf_model*"],
    )
    print("      ✓ LLaVA downloaded to models/llava_main/")


def download_biomedclip():
    print("\n[2/2] Downloading BioMedCLIP (medical embedding model, optional)...")
    print("      Size: ~400MB")
    snapshot_download(
        repo_id="microsoft/BiomedCLIP-PubMedBERT_256-vit_base_patch16_224",
        local_dir="models/biomedclip",
    )
    print("      ✓ BioMedCLIP downloaded to models/biomedclip/")


if __name__ == "__main__":
    os.makedirs("models", exist_ok=True)

    print("=" * 60)
    print("  MedVision AI — Model Downloader")
    print("=" * 60)

    choice = input("\nDownload options:\n  1 - LLaVA only (required)\n  2 - LLaVA + BioMedCLIP\nChoice [1/2]: ").strip()

    try:
        download_llava()
        if choice == "2":
            download_biomedclip()
        print("\n✓ All models downloaded successfully.")
        print("  Update .env: LLM_MODEL_PATH=models/llava_main")
    except Exception as e:
        print(f"\n✗ Download failed: {e}")
        print("  Make sure you have: pip install huggingface_hub")
        print("  For gated models run: huggingface-cli login")
        sys.exit(1)
