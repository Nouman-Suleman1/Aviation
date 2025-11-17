#!/usr/bin/env bash

# e.g. "awarnys-dev"
TAG=$1

# e.g. "440680873012.dkr.ecr.us-east-1.amazonaws.com/prod-feed-cffex"
REPO=$2

export AWS_PROFILE=awarnys

docker build . -t ${TAG}
docker tag ${TAG}:latest 440680873012.dkr.ecr.us-east-1.amazonaws.com/${REPO}:latest
aws ecr get-login-password --region us-east-1 | \
    docker login --username AWS --password-stdin 440680873012.dkr.ecr.us-east-1.amazonaws.com/${REPO}
docker push 440680873012.dkr.ecr.us-east-1.amazonaws.com/${REPO}:latest
