# Web thu thập hội thoại NCKH. Build context = thư mục web/ (chứa app/ và viet_gym/).
FROM python:3.12-slim
ARG SEATAU_COMMIT=312f3e6eb87c94ad2554a74cc4f4b96baa6f89f9
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
WORKDIR /opt
# SEATauBench pin đúng commit đã kiểm thử; bỏ kết quả/analyses (~620 MB) không cần khi chạy
RUN git clone https://github.com/SEACrowd/SEATauBench seatau && cd seatau && git checkout $SEATAU_COMMIT \
 && rm -rf data/tau2/results data/analyses .git/objects/pack/*.pack.bak \
 && pip install --no-cache-dir -e ".[gym]" fastapi jinja2 python-multipart uvicorn "psycopg[binary,pool]"
COPY app /opt/web/app
COPY viet_gym /opt/web/viet_gym
COPY scripts /opt/web/scripts
# Overlay Việt hóa tên/địa chỉ retail (scripts/vietnamize). Chỉ dùng khi đặt TAU2_DATA_DIR=/opt/nckh_vi_data.
RUN cd /opt/seatau && python /opt/web/scripts/vietnamize/vietnamize.py --src /opt/seatau/data --out /opt/nckh_vi_data --seed 300
ENV SEATAU_DIR=/opt/seatau TAU2_DATA_DIR=/opt/seatau/data NCKH_DATA_DIR=/var/nckh PYTHONUNBUFFERED=1 \
    SEATAU_COMMIT=$SEATAU_COMMIT
WORKDIR /opt/seatau
EXPOSE 8000
# 1 worker BẮT BUỘC (env hội thoại sống trong RAM của process). --no-access-log: không ghi IP người tham gia
# ra stdout (Render giữ log ngoài tầm kiểm soát của nhóm; DMP G4). Proxy của Render vẫn tự ghi log riêng.
CMD ["sh", "-c", "uvicorn main:app --app-dir /opt/web/app --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --proxy-headers --forwarded-allow-ips '*' --no-access-log"]
