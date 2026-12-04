.PHONY: up down logs seed test-backend test-frontend lint

up:
	docker compose up --build

down:
	docker compose down

logs:
	docker compose logs -f

seed:
	cd backend && python -m app.db.seed

test-backend:
	cd backend && pytest

test-frontend:
	cd frontend && npm test

lint:
	cd backend && ruff check app tests
	cd frontend && npm run lint
