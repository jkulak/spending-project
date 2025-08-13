# Notes

There are no tools installed locally. Everything is done using docker containers.

## Adminer

```
docker run --rm --name adminer -p 8080:8080 --network spendings_spendings-network adminer:latest
```

Run: http://localhost:8080/?server=db&username=app_user&db=spendings

## Working with Alembic

```
docker exec spendings-dev alembic upgrade head
```

### Check current migration status
```
docker exec spendings-dev alembic current
```

### View migration history
```
docker exec spendings-dev alembic history
```

## CSV Importer

Place the CSV file you want to import in the `./data/` directory.

Import CSV files into the database using the following command:
```
docker exec spendings-dev python -m cli.import_command /app/data/PocketExpense_data_20240621.csv
```
