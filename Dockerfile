FROM python:3.10-slim
WORKDIR /app
COPY requirements-mvp.txt /app/
RUN python -m pip install --upgrade pip && pip install -r requirements-mvp.txt
COPY . /app
CMD ["python", "-m", "gpt5_video_translate.web.app"] 