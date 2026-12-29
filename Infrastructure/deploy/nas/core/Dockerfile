FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    TZ=Asia/Shanghai

RUN apt-get update && apt-get install -y --no-install-recommends \
        curl ca-certificates bash fonts-wqy-zenhei \
        libgl1 libglib2.0-0 libsm6 libxext6 libxrender1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Dependencies are installed on the PC during image build; the NAS never
# installs or pulls anything.
COPY ["Question Core/requirements-persistence.txt", "/tmp/req/qcore-persistence.txt"]
COPY ["Question Core/requirements-strict-adapter.txt", "/tmp/req/qcore-strict.txt"]
COPY ["Teaching Script Compiler/requirements.txt", "/tmp/req/tsc.txt"]
RUN pip install --upgrade pip supervisor python-multipart \
    && pip install -r /tmp/req/qcore-persistence.txt \
       -r /tmp/req/qcore-strict.txt \
       -r /tmp/req/tsc.txt

COPY ["Question Core/question_core", "/app/Question Core/question_core"]
COPY ["Question Core/strict_adapter", "/app/Question Core/strict_adapter"]
COPY ["Question Core/data/knowledge_map", "/app/Question Core/data/knowledge_map"]
COPY ["Teaching Script Compiler/tsc_compiler", "/app/Teaching Script Compiler/tsc_compiler"]
COPY ["Teaching Script Compiler/run_tsc_server.py", "/app/Teaching Script Compiler/run_tsc_server.py"]
COPY ["Teaching Script Compiler/schema", "/app/Teaching Script Compiler/schema"]
COPY ["Preprocessing/exam_import", "/app/Preprocessing/exam_import"]
COPY ["Knowledge Intelligence/Retrieval", "/app/Knowledge Intelligence/Retrieval"]
COPY ["core/supervisord.conf", "/etc/supervisord.conf"]
RUN mkdir -p "/app/Knowledge Intelligence/Retrieval" \
    && ln -s /app/retrieval-index "/app/Knowledge Intelligence/Retrieval/.index" \
    && sed -i 's/\r$//' /etc/supervisord.conf

ENV PYTHONPATH="/app/DeepTutor:/app/Question Core:/app/Teaching Script Compiler:/app"
ENV QCORE_STUDENT_API_HOST=0.0.0.0 \
    QCORE_STUDENT_API_PORT=8811 \
    AITUTORS_RETRIEVAL_HOST=0.0.0.0 \
    AITUTORS_RETRIEVAL_PORT=8810 \
    TSC_DATA_DIR=/app/data/tsc \
    TSC_QCORE_ROOT="/app/Question Core"

EXPOSE 8810 8811 8812 8820
CMD ["supervisord", "-c", "/etc/supervisord.conf"]
