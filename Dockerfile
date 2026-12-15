# Optional container for the pipeline. Tested 2026-10-16 under Docker (colima) on an Apple-silicon Mac: on linux/arm64 make check
# passes at e8a4db1 (about 7 minutes with 6 CPUs); linux/amd64 builds and runs under QEMU emulation, about 40 times slower.
# make reproduce needs more memory than that VM had (10 GiB, on a 16 GiB Mac): on 2026-10-17 the canonical run's robustness step was
# killed by the VM's out-of-memory killer at 8.0 GB resident, after its headline step had matched macOS on all 1,000 draws (phase 7,
# E.1). Give the VM more memory or swap for the full run.
# The committed runs reproduce byte for byte on the platform they were made on (macOS arm64, CPython 3.12, uv.lock). In a Linux
# container expect agreement to floating-point tolerance only. Since the PERT draws (phase 7, decision 6) SciPy's quantile functions
# differ by a few ulps between the platforms (FIX-017): the 200-draw replication of the canonical run p6-2c20f5afd7eb (make replication)
# differs from macOS by at most 4.6e-13 months on linux/arm64, its percentiles all within the tolerance (validation/replication/);
# at e8a4db1, before PERT, emulated linux/amd64 differed by up to 2e-14. pipeline.runs.compare reports such differences as unexplained.
#   docker build -t match .
#   docker run --rm match make check
#   docker run --rm match python -m model.run ...    (python is the environment's; add -v "$PWD/runs:/match/runs" to keep a run)
# uv 0.13.1's images are Debian trixie (there is no bookworm tag). .python-version is copied before the sync so that the environment
# is made with the pinned CPython 3.12.12 (uv downloads it; the image's own Python is a later 3.12) and `uv run` does not recreate it.
# uv's cache is a build cache mount, not part of the image (about 1 GB, mostly the quarto-cli build).
FROM ghcr.io/astral-sh/uv:0.13.1-python3.12-trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends make git && rm -rf /var/lib/apt/lists/*
WORKDIR /match
ENV UV_PROJECT_ENVIRONMENT=/opt/venv PATH=/opt/venv/bin:$PATH
COPY pyproject.toml uv.lock .python-version ./
RUN --mount=type=cache,target=/root/.cache/uv UV_LINK_MODE=copy uv sync --frozen --no-install-project
COPY . .
# Install the project itself (editable, from /match) now that its source is in the image: the sync above leaves it out so that the
# dependency layer is cached across source changes, but without this the evkit command is missing and, at run time with no cache
# mount, `uv run --frozen` would try to build match-model (it needs setuptools from the network) and fail offline (BUG-07, D-RS-AUD-01).
RUN --mount=type=cache,target=/root/.cache/uv UV_LINK_MODE=copy uv sync --frozen
CMD ["make", "check"]
