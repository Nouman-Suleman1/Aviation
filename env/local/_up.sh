#!/bin/bash
docker-compose -f docker-compose.yml -f ./env/docker-compose.local.yml up --build