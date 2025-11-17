Awarnys Avaition
=====================

# venv

Create a virtual environment:

    python3 -m venv venv
    source venv/bin/activate

Then run:

    cp requirements/base.php requirements.txt
    python3 -m pip install -r requirements.txt


Getting Started
---------------
To start the project for local development see the `DOCKER_README` file.

Once set up and running use the following to login to the admin site:
 
    email@mail.com / password
    
This user will not have any company associated to it so you should create your own login using the "signup" link on the
home page. 
    
To access the postgres sql tables use the following:

    Server Host: localhost
    Username: aviation_dev
    Password: rP2maEe3
    Port: 5432
    Database: aviation_dev

## Database Commands

DELETE FROM django_session WHERE expire_date < now();

db/01_awarnys_dump_from_restore_121719.sql filter=lfs diff=lfs merge=lfs -text
*.sql filter=lfs diff=lfs merge=lfs -text

## Syncing from Prod to Staging

    aws --profile awarnys s3 sync s3://aviation-static-files/attachments s3://aviation-staging-static-files/attachments
    aws --profile awarnys s3 sync s3://aviation-static-files/avatars s3://aviation-staging-static-files/avatars
