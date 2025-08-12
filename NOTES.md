http://localhost:8080/?server=db&username=app_user&db=spendings

docker run --rm --name adminer -p 8080:8080 \
  --network "$(docker inspect -f '{{range $k,$v := .NetworkSettings.Networks}}{{println $k}}{{end}}' spendings-db | head -n1)" \
  adminer:latest


docker run --rm --name adminer -p 8080:8080 --network spendings_spendings-network adminer:latest
