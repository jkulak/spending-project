When running
`docker compose up`

Connection to the db works, because the service are in one compose.yml and see each other using service names.

It does not work when running DevContainer because the services are not on the same network, so they cannot communicate with each other using service names. Instead, you need to use the host machine's IP address or hostname to connect to the services.
