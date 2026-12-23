FROM geonode/geonode-base:latest-ubuntu-24.04
LABEL GeoNode development team

RUN mkdir -p /usr/src/delft

RUN apt-get update -y && apt-get install curl wget unzip gnupg2 locales netcat-openbsd -y

RUN sed -i -e 's/# C.UTF-8 UTF-8/C.UTF-8 UTF-8/' /etc/locale.gen && \
    locale-gen
ENV LC_ALL=C.UTF-8
ENV LANG=C.UTF-8

WORKDIR /usr/src/delft

COPY src/tasks.py \
    src/entrypoint.sh \
    /usr/src/delft/

COPY src/wait-for-databases.sh /usr/bin/wait-for-databases
RUN chmod +x /usr/bin/wait-for-databases
RUN chmod +x /usr/src/delft/tasks.py \
    && chmod +x /usr/src/delft/entrypoint.sh

COPY src/celery.sh /usr/bin/celery-commands
RUN chmod +x /usr/bin/celery-commands

COPY src/celery-cmd /usr/bin/celery-cmd
RUN chmod +x /usr/bin/celery-cmd

RUN python -m pip install -U pip setuptools wheel

RUN apt-get autoremove --purge &&\
    apt-get clean &&\
    rm -rf /var/lib/apt/lists/*

ENV CACHE_BUSTER=17.12.2026
COPY src/ /usr/src/delft/
RUN pip install --upgrade --no-cache-dir -r requirements.txt
RUN yes w | pip install -e .

EXPOSE 8000

# We provide no command or entrypoint as this image can be used to serve the django project or run celery tasks
# ENTRYPOINT /usr/src/delft/entrypoint.sh
