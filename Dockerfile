FROM python:3.10-buster

RUN mkdir -p /usr/apps/awarnys /usr/apps/awarnys/aviation

# This will help manage the pip cache so that docker won't
# attempt to reinstall everything during every build.

# build tools for native dependencies
RUN apt-get update --fix-missing && \
    apt-get install -y g++ python3-dev libboost-python-dev git graphicsmagick libgraphicsmagick++1-dev python-pgmagick

ADD ./requirements /usr/apps/awarnys/requirements/
RUN ls /usr/apps/awarnys
WORKDIR /usr/apps/awarnys/requirements
RUN git config --global url."https://".insteadOf git://
RUN pip3 install -r prod.pip

WORKDIR /usr/apps/awarnys
ADD ./aviation/ /usr/apps/awarnys/aviation/
ADD ./env/docker-entrypoint.sh /usr/apps/awarnys/
ADD ./env/staging-entrypoint.sh /usr/apps/awarnys/
ADD ./env/prod-entrypoint.sh /usr/apps/awarnys/
ADD ./env/fix_migrations.sh /usr/apps/awarnys/
ADD ./env/wait-for-it.sh /usr/apps/awarnys/
ADD ./manage.py /usr/apps/awarnys/

RUN chmod 755 /usr/apps/awarnys/*.sh

ENTRYPOINT ["/usr/apps/awarnys/staging-entrypoint.sh"]
