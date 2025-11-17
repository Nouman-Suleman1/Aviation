#!/bin/bash

# -t 5 is a time out of 5 seconds and localhost:5432 is the port it's checking.
# Everything after -- if the command to run if the port is running.
# It needs about 5 seconds bec after 1 or two the port is open, but the db info is not created in it yet

# ./wait-for-it.sh -t 15 $DB_HOST:$DB_PORT -- python3 -Wd ./manage.py makemigrations
# python3 -Wd ./manage.py migrate --fake

# Set the timezone.
if [ "$SET_CONTAINER_TIMEZONE" = "true" ]; then
    echo America/Denver >/etc/timezone && \
    ln -sf /usr/share/zoneinfo/America/Denver /etc/localtime && \
    dpkg-reconfigure -f noninteractive tzdata
	echo "Container timezone set to: $CONTAINER_TIMEZONE"
else
	echo "Container timezone not modified"
fi

#if [ -n "$SEED_DATA" ]; then
#    echo "Running seed data scripts"
#    python3 -Wd ./manage.py loaddata seed
#    # echo "from django.contrib.auth.models import User; User.objects.create_superuser('aviation_dev', 'email@mail.com', 'password')" | python3 -Wd ./manage.py shell
#
#    echo "Loading location data, aprox. 1 minute from now should be finished"
#    timeout 10s python3 -Wd ./manage.py update_locations_ourairports ./aviation/apps/location/data/airports.csv ./aviation/apps/location/data/regions.csv \
#    ./aviation/apps/location/data/countries.csv
#    echo "************************************ done loading location data ************************************"
#fi

#echo "***************************** making migrations and applying them ******************************"
# python3 manage.py migrate account --fake
# python3 manage.py migrate actstream --fake
# python3 manage.py migrate admin --fake
# python3 manage.py migrate attachmentsform --fake
# python3 manage.py migrate auth
# python3 manage.py migrate authorization --fake
# python3 manage.py migrate financial --fake
# python3 manage.py migrate category
# python3 manage.py migrate discussions --fake
# python3 manage.py migrate expenses --fake
# python3 manage.py migrate extservices --fake
# python3 manage.py migrate identities --fake
# python3 manage.py migrate invoices --fake
# python3 manage.py migrate mru_location
# python3 manage.py migrate notifications --fake
# python3 manage.py migrate services --fake
# python3 manage.py migrate sites --fake
# python3 manage.py migrate subscriptions --fake

#python3 manage.py makemigrations
#python manage.py makemigrations --merge
#python3 manage.py migrate

#python3 manage.py migrate account --fake
#python3 manage.py migrate actstream --fake
#python3 manage.py migrate admin --fake
#python3 manage.py migrate attachmentsform --fake
#python3 manage.py migrate auth --fake
#python3 manage.py migrate authorization --fake
#python3 manage.py migrate category --fake
#python3 manage.py migrate contenttypes --fake
#python3 manage.py migrate discussions --fake
#python3 manage.py migrate easy_thumbnails --fake
#python3 manage.py migrate expenses --fake
#python3 manage.py migrate enterprise --fake
#python3 manage.py migrate extservices --fake
#python3 manage.py migrate identities --fake
#python3 manage.py migrate invoices --fake
#python3 manage.py migrate mru_location --fake
#python3 manage.py migrate notifications --fake
#python3 manage.py migrate services --fake
#python3 manage.py migrate sites --fake
#python3 manage.py migrate subscriptions --fake
#python3 manage.py migrate sessions --fake
#python3 manage.py migrate thumbnail --fake
#python3 manage.py migrate track --fake
#python3 manage.py migrate financial --fake-initial


#echo "************************************ server running on 8080 ************************************"
#python3 -Wd ./manage.py check

echo "Starting server"
python3 -Wd ./manage.py runserver_plus --verbosity 3 0.0.0.0:8080
