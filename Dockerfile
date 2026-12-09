FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home --uid 10001 nelamitra && mkdir /data && chown nelamitra /data
COPY .streamlit .streamlit
COPY app.py demo_cli.py ./
COPY nelamitra nelamitra
COPY samples samples
ENV NELAMITRA_DATA_DIR=/data PYTHONDONTWRITEBYTECODE=1
USER nelamitra
EXPOSE 8501
VOLUME ["/data"]
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health', timeout=3)"
CMD ["python","-m","streamlit","run","app.py","--server.address=0.0.0.0","--server.port=8501"]
