FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY bot.py studio.py logic.py atlas.py launch.py crew.py workflows.py ai_hub.py budget.py ./
CMD ["python","launch.py"]
