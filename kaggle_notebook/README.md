## Kaggle AI Server Setup

This notebook runs a small FastAPI server on Kaggle. The server sends each image to **Gemini 2.5 Flash**, which runs on Google's servers, so the notebook does not need a GPU.

1. Open `kaggle_notebook/kaggle_medvision_server.ipynb` on Kaggle
2. Add secrets: `GEMINI_API_KEY` and `NGROK_TOKEN`
3. Turn Internet on (a GPU is not needed)
4. Run all cells
5. Copy the ngrok address to Django `.env` as `COLAB_API_URL`

Use only the base address, such as `https://your-ngrok-url.ngrok-free.app`. The notebook prints it with `/diagnose` at the end, but leave that part out because Django adds it.

The server has no login, so anyone with the address can use it while it is running. Stop the notebook when you are done, and clear its output before you share it.
