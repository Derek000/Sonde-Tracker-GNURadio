
FROM ghcr.io/gnuradio/gnuradio:3.10

WORKDIR /app
COPY . /app
RUN python3 -m pip install --upgrade pip && \
    pip install -e .

# Default: no exposed ports
ENTRYPOINT ["python", "-m", "gr_sonde.cli.sonde_tracker", "--config", "configs/default.yml"]
