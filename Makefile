.PHONY: up down migrate seed test lint fmt createsuperuser collectstatic

up:
	docker compose up --build

down:
	docker compose down

migrate:
	docker compose run --rm web python manage.py migrate

seed:
	docker compose run --rm web python manage.py loaddata estimation/fixtures/seed_data.json

createsuperuser:
	docker compose run --rm web python manage.py createsuperuser

collectstatic:
	docker compose run --rm web python manage.py collectstatic --noinput

test:
	docker compose run --rm web pytest

lint:
	docker compose run --rm web ruff check .

fmt:
	docker compose run --rm web black .
