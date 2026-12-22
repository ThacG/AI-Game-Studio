FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY bot.py studio.py logic.py atlas.py launch.py crew.py workflows.py ai_hub.py budget.py routing.py journal.py headquarters.py pipeline.py bridge.py social.py development.py v7core.py service.py isla.py community.py founder.py web_portal.py engine.mjs arcade.py controls.py console9.py mission11.py lab11.py ./
COPY assets/ ./assets/
CMD ["python","launch.py"]
