Installation - DOCKER
=====================

Pre-Requisites
==============

Download and install docker on your computer

* https://docs.docker.com/get-started/
* https://docs.docker.com/install/

Linux users may want to make sure that they are added to the docker group. You will need to log out and then log back in after running this command:

    sudo usermod -aG docker ${USER}
   

Starting up the first time
==========================

Everything we need is in the `env/local` folder. However, we want to be able to run the commands from the root directory,
so we are going to create simlinks for the relevant files.

Navigate to the `awarnys-aviation` repo folder, then type the following commands:

    ln -s ./env/local/docker-compose.local.yml ./docker-compose.yml
    ln -s ./env/local/local.env ./.env
    ln -s ./env/local/_up.sh ./_up
    
Now, we need to start up for the first time. This may take a while (6-10 minutes).

    ./_up    
    
If you receive an error about `awarnys-net`, run the command 

    docker network create awarnys-net

And then run the start up command again.

Once location services has finished loading, go to http://localhost:8080, and the page should be running normally

Closing down
============

Go back to the terminal and hit CTRL+C to stop the service.


Starting up and Closing down AFTER you've already done it once
==============================================================

Anytime you change anything, you will need to close and "re-up" using the same start up and close commands as described above.