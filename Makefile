.PHONY: dev rebuild dev-lite dev-lite-client dev-docker docs-dev docs-build docs-generate adr-new
.PHONY: dev-ultra-lite-infra dev-ultra-lite-server dev-bot dev-full
.PHONY: prod prod-cloudflare prod-resume prod-resume-cloudflare prod-resume-tunnel prod-live prod-resume-nginx-test test lint lint-check type-check check check-symlinks check-communities-drift migrate db-init db-init-ultra-lite db-reset seed-db seed-db-ultra-lite reindex-search backup backup-install down logs bot-logs
.PHONY: maintenance sync cleanup logs-rotate docker-maintain update ops-self-check restore-drill
.PHONY: update-deps

msg ?=
TITLE ?=
BUILD_FLAG ?=
COMPOSE_CACHE = -f docker-compose.cache.yml
COMPOSE_LITE = -f docker-compose.yml -f docker-compose.lite.yml $(COMPOSE_CACHE)
COMPOSE_BASE_CACHE = -f docker-compose.yml $(COMPOSE_CACHE)
COMPOSE_DOCKER = -f docker-compose.yml -f docker-compose.docker-client.yml $(COMPOSE_CACHE)
COMPOSE_ULTRA = docker compose -f docker-compose.yml -f docker-compose.ultra-lite.yml
DOCKER_BUILD = DOCKER_BUILDKIT=1 COMPOSE_DOCKER_CLI_BUILD=1
ULTRA_LITE_ENV = GLORNG_ENV_FILE=$(CURDIR)/.env UV_PROJECT_ENVIRONMENT=/tmp/glorng-server-venv MEDIA_DIR=$(CURDIR)/server/media
# Default daily stack services (no client image).
LITE_SERVICES = mongodb redis server nginx

dev:
	@echo ""
	@echo "dev (lite): mongodb, redis, API, nginx are starting."
	@echo "  http://localhost needs host Vite — run in another terminal: make dev-lite-client"
	@echo "  Or use http://localhost:3000 after Vite is up (API docs: http://127.0.0.1:8000/api/docs)"
	@echo ""
	$(DOCKER_BUILD) docker compose $(COMPOSE_LITE) up $(BUILD_FLAG) $(LITE_SERVICES)

rebuild:
	@$(MAKE) BUILD_FLAG=--build dev

dev-lite: dev

dev-lite-client:
	cd client && npm run dev

dev-docker:
	@echo ""
	@echo "dev-docker: full stack in Docker including Vite client container."
	@echo ""
	$(DOCKER_BUILD) docker compose $(COMPOSE_DOCKER) --profile docker-client up $(BUILD_FLAG)

dev-ultra-lite-infra:
	$(DOCKER_BUILD) $(COMPOSE_ULTRA) $(COMPOSE_CACHE) up -d mongodb redis
	$(DOCKER_BUILD) $(COMPOSE_ULTRA) $(COMPOSE_CACHE) run --rm migrate

dev-ultra-lite-server:
	cd server && $(ULTRA_LITE_ENV) uv sync --frozen && $(ULTRA_LITE_ENV) uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload --reload-dir app --forwarded-allow-ips=127.0.0.1 --no-access-log

dev-bot:
	$(DOCKER_BUILD) docker compose $(COMPOSE_BASE_CACHE) --profile bot up $(BUILD_FLAG)

dev-full:
	$(DOCKER_BUILD) docker compose $(COMPOSE_DOCKER) --profile bot --profile docker-client up $(BUILD_FLAG)

# Resume-first cut: no todobot / embedded scheduler.
RESUME_SERVICES = mongodb redis migrate server client nginx
COMPOSE_RESUME = -f docker-compose.prod.yml $(COMPOSE_CACHE) -f docker-compose.resume.yml
COMPOSE_RESUME_CF = -f docker-compose.prod.yml -f docker-compose.cloudflare.yml $(COMPOSE_CACHE) -f docker-compose.resume-cloudflare.yml
COMPOSE_RESUME_TUNNEL = -f docker-compose.prod.yml $(COMPOSE_CACHE) -f docker-compose.resume-tunnel.yml
COMPOSE_LIVE = $(COMPOSE_RESUME_TUNNEL) -f docker-compose.ecosystem.yml
TUNNEL_HTTP_BIND ?= 127.0.0.1:8080

prod:
	$(DOCKER_BUILD) docker compose -f docker-compose.prod.yml $(COMPOSE_CACHE) up --build -d

prod-cloudflare:
	$(DOCKER_BUILD) docker compose -f docker-compose.prod.yml -f docker-compose.cloudflare.yml $(COMPOSE_CACHE) up --build -d

prod-resume:
	@echo ""
	@echo "prod-resume: CV-only origin (no todobot)."
	@echo ""
	$(DOCKER_BUILD) docker compose $(COMPOSE_RESUME) up --build -d $(RESUME_SERVICES)

prod-resume-cloudflare:
	@echo ""
	@echo "prod-resume-cloudflare: CV-only origin + Cloudflare TLS (no todobot)."
	@echo ""
	$(DOCKER_BUILD) docker compose $(COMPOSE_RESUME_CF) up --build -d $(RESUME_SERVICES)

prod-resume-tunnel:
	@echo ""
	@echo "prod-resume-tunnel: CV-only loopback ($(TUNNEL_HTTP_BIND)) behind cloudflared (no todobot)."
	@echo ""
	NGINX_HTTP_BIND=$(TUNNEL_HTTP_BIND) $(DOCKER_BUILD) docker compose $(COMPOSE_RESUME_TUNNEL) up --build -d $(RESUME_SERVICES)

# Live VPS stack: resume-tunnel cut plus the ecosystem-internal overlay.
prod-live:
	@echo ""
	@echo "prod-live: CV-only loopback ($(TUNNEL_HTTP_BIND)) + ecosystem-internal (no todobot)."
	@echo ""
	NGINX_HTTP_BIND=$(TUNNEL_HTTP_BIND) $(DOCKER_BUILD) docker compose $(COMPOSE_LIVE) up --build -d $(RESUME_SERVICES)

prod-resume-nginx-test:
	$(DOCKER_BUILD) docker compose $(COMPOSE_RESUME) run --rm --no-deps nginx nginx -t
	NGINX_HTTP_BIND=$(TUNNEL_HTTP_BIND) $(DOCKER_BUILD) docker compose $(COMPOSE_RESUME_TUNNEL) run --rm --no-deps nginx nginx -t
	@if [ -f deploy/cloudflare/origin.pem ] && [ -f deploy/cloudflare/origin.key ]; then \
		$(DOCKER_BUILD) docker compose $(COMPOSE_RESUME_CF) run --rm --no-deps nginx nginx -t; \
	else \
		echo "Skipping Cloudflare resume nginx -t (deploy/cloudflare/origin.pem or origin.key missing)."; \
	fi

down:
	docker compose $(COMPOSE_LITE) --profile bot --profile docker-client down

logs:
	docker compose $(COMPOSE_LITE) logs -f

bot-logs:
	docker compose $(COMPOSE_BASE_CACHE) --profile bot logs -f todobot

test:
	docker compose $(COMPOSE_LITE) exec server pytest -v

lint:
	docker compose $(COMPOSE_LITE) exec server ruff check --fix . && docker compose $(COMPOSE_LITE) exec server ruff format .

lint-check:
	docker compose $(COMPOSE_LITE) exec server ruff check . && docker compose $(COMPOSE_LITE) exec server ruff format --check .

type-check:
	docker compose $(COMPOSE_LITE) exec server mypy app

check-symlinks:
	bash scripts/check_symlinks.sh

check-communities-drift:
	bash scripts/check_communities_drift.sh

# Public HTTPS origin required for client production build (Open Graph in index.html).
CLIENT_BUILD_ORIGIN ?= https://ci.example.test

check: lint-check type-check test
	cd client && npm run lint && npm run format:check && npm run test
	cd client && VITE_PUBLIC_ORIGIN=$(CLIENT_BUILD_ORIGIN) npm run build:check

db-init:
	$(DOCKER_BUILD) docker compose $(COMPOSE_LITE) run --rm migrate

db-init-ultra-lite:
	$(COMPOSE_ULTRA) run --rm migrate

migrate: db-init

db-reset:
	docker compose $(COMPOSE_LITE) down -v
	docker compose $(COMPOSE_LITE) up -d mongodb redis
	$(DOCKER_BUILD) docker compose $(COMPOSE_LITE) run --rm migrate

seed-db:
	docker compose $(COMPOSE_LITE) exec server python -m app.db.seed

seed-db-ultra-lite:
	cd server && $(ULTRA_LITE_ENV) uv run python -m app.db.seed

reindex-search:
	docker compose $(COMPOSE_LITE) exec server python scripts/reindex_search.py

backup:
	bash scripts/db_maintenance.sh

restore-drill:
	bash scripts/restore_drill.sh

maintenance:
	bash scripts/ops_job.sh maintenance

sync:
	bash scripts/ops_job.sh sync

cleanup:
	bash scripts/ops_job.sh cleanup

logs-rotate:
	bash scripts/ops_job.sh logs-rotate

docker-maintain:
	bash scripts/ops_job.sh docker-maintain

update:
	bash scripts/ops_job.sh update

ops-self-check:
	bash scripts/ops_job.sh --self-check

backup-install:
	bash scripts/install_backup_cron.sh

docs-generate:
	cd server && GLORNG_ENV_FILE=$(CURDIR)/server/tests/.env.test \
		UV_PROJECT_ENVIRONMENT=/tmp/glorng-server-venv \
		uv run python ../scripts/generate_docs.py

docs-dev: docs-generate
	cd docs && npm run dev

docs-build: docs-generate
	cd docs && npm run build

adr-new:
	TITLE="$(TITLE)" bash scripts/adr-new.sh

update-deps:
	python3 scripts/update_dependency_versions.py
