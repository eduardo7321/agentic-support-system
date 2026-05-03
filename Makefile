# Makefile
.PHONY: up down test

up:
	docker-compose up -d
	cd backend && uvicorn app.main:app --reload

worker:
	cd worker && python -m app.consumer

test:
	pytest backend/tests worker/tests

setup:
	pip install -r backend/requirements.txt
	pip install -r worker/requirements.txt