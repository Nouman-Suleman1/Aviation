FROM python:3.10-buster

RUN mkdir -p /usr/apps/awarnys /usr/apps/awarnys/aviation

# This will help manage the pip cache so that docker won't
# attempt to reinstall everything during every build.

# build tools for native dependencies
RUN apt-get update --fix-missing && \
    apt-get install -y g++ python3-dev libboost-python-dev git graphicsmagick libgraphicsmagick++1-dev python-pgmagick

COPY ./requirements /usr/apps/awarnys/requirements/
RUN ls /usr/apps/awarnys
WORKDIR /usr/apps/awarnys/requirements
RUN git config --global url."https://".insteadOf git://
RUN pip3 install -r prod.pip

WORKDIR /usr/apps/awarnys
COPY ./aviation/ /usr/apps/awarnys/aviation/
COPY ./env/docker-entrypoint.sh /usr/apps/awarnys/
COPY ./env/wait-for-it.sh /usr/apps/awarnys/
ADD ./env/fix_migrations.sh /usr/apps/awarnys/
COPY ./manage.py /usr/apps/awarnys/

RUN chmod 755 /usr/apps/awarnys/docker-entrypoint.sh
RUN chmod 755 /usr/apps/awarnys/wait-for-it.sh
RUN chmod 755 /usr/apps/awarnys/fix_migrations.sh

ENTRYPOINT ["/usr/apps/awarnys/docker-entrypoint.sh"]
