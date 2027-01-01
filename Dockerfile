# MISO_connection (TRO 2023): IM and TBB connection planning, headless, CPU only.
# Build: docker build -t osrr/freeformrobotics__miso_connection:demo .
# Demo:  docker run --rm --init osrr/freeformrobotics__miso_connection:demo
#        (add -v <dir>:/results, writable by uid 1000 or with --user, to keep the figure)
# Experiments: docker run --rm --init -v <dir>:/results <image> python docker/experiments.py --help
# Upstream files are copied unchanged; /data and /results are the folders its scripts expect.
FROM python:3.8-slim-bullseye
ENV PYTHONUNBUFFERED=1 MPLBACKEND=Agg MPLCONFIGDIR=/tmp/mpl OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
RUN pip install --no-cache-dir numpy==1.21.6 scipy==1.7.3 networkx==2.6.3 anytree==2.8.0 \
      matplotlib==3.4.3 graphviz==0.19.1 progressbar2==3.55.0
# The installable version of the algorithms (branch "package")
RUN pip install --no-cache-dir https://github.com/FreeformRobotics/MISO_connection/archive/98b9eb5e3a1a9d02de5f53eed2dcb39bd41cdcaf.tar.gz
COPY . /code
# The Procrustes library that the authors bundle for the local_procrustes comparison
RUN python -m zipfile -e /code/other_algorithms/local_procrustes_and_softassign/procrustes_install.zip /opt/procrustes_src \
 && pip install --no-cache-dir --no-deps /opt/procrustes_src/procrustes
RUN useradd -m demo \
 && mkdir -p /results /data/results/CNL_Pairing /data/results/EXP_Pairing \
 && chmod -R 777 /results /data
WORKDIR /code
USER demo
CMD ["python", "docker/demo.py"]
