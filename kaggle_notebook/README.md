## Kaggle AI Server Setup

The AI inference runs on Google Kaggle (free T4 GPU).

1. Open `kaggle_notebook/kaggle_medvision_server.ipynb` on Kaggle
2. Add secrets: `GEMINI_API_KEY` and `NGROK_TOKEN`
3. Set runtime: GPU T4 x2
4. Enable Internet: On
5. Run all cells
6. Copy ngrok URL to Django `.env` as `COLAB_API_URL`