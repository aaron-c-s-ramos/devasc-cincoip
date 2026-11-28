# Container image of CincoIP.
#
# Build:  docker build --tag cincoip .
# Run:    docker run --rm cincoip --ip 8.8.8.8
#
# The CI/CD pipeline builds this image and publishes it to
# ghcr.io/aaron-c-s-ramos/devasc-cincoip.
#
# Feature owner: Aaron Christopher S. Ramos (branch feature/ci-pipeline).

FROM python:3.13-slim

# This label links the image to the repository on GitHub.
LABEL org.opencontainers.image.source="https://github.com/aaron-c-s-ramos/devasc-cincoip" \
      org.opencontainers.image.description="CincoIP - public IPv4 and IPv6 address information for network technicians"

# Do not write .pyc files, and show the output immediately.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install the library first. Docker then keeps this layer in its cache
# when only the application code changes.
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt

COPY main.py .
COPY cincoip/ cincoip/

# Run the application as a user without administrator rights.
RUN useradd --create-home --uid 10001 cincoip
USER cincoip

ENTRYPOINT ["python", "main.py"]
