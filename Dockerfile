# Rebuild the reviewed extension from source. Never ship the compiler.
FROM python:3.11-trixie@sha256:451ded09f0f625f8e484ce55d0652460361878e613687bd20609d83e1f3d888e AS pillow-build
COPY security/build_pillow.py security/pillow_backport.py security/pillow.patch /build/
RUN python /build/build_pillow.py /out

FROM scratch AS pillow-output
COPY --from=pillow-build /out/ /

FROM python:3.11-slim

# Run as ROOT (no USER switch). Hugging Face mounts Storage Buckets writable for
# UID 0 only (the FUSE mount is id-mapped to user_id=0); a non-root UID-1000
# container gets "unable to open database file" / Permission denied on the
# /data bucket, so our live-data snapshots would silently fail. Root is the same
# mode Gradio Spaces run in by default. We still create the user dir for a stable
# HOME/WORKDIR. See the persistence notes / DEPLOY.md.
RUN useradd -m -u 1000 user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH

WORKDIR $HOME/app

# Local OCR reads rendered pages through pipes without saving source files.
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng && \
    rm -rf /var/lib/apt/lists/*

# Install dependencies first (lets Docker cache this layer)
COPY --chown=user requirements.txt .
RUN python -m pip install --no-cache-dir --require-hashes --only-binary=:all: -r requirements.txt && \
    python -m pip check

COPY security/pillow_backport.py security/PILLOW-LICENSE security/
COPY --from=pillow-output /imagemath.so /tmp/imagemath.so
RUN python security/pillow_backport.py --install /tmp/imagemath.so && rm /tmp/imagemath.so

# Copy the rest of your app
COPY --chown=user . .
RUN python -m security.pillow_backport

# Hugging Face serves apps on port 7860
EXPOSE 7860
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860"]
