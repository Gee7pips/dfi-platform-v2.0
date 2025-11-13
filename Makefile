# DFI Platform v2.0 - Extended Makefile
# Complete automation for development, testing, and deployment

.PHONY: help install test lint format clean docker k8s terraform gcp all

# Variables
PROJECT_ID ?= $(shell gcloud config get-value project)
REGION ?= africa-south1
ZONE ?= africa-south1-a
CLUSTER_NAME ?= dfi-platform-cluster
IMAGE_NAME = dfi-platform-api
IMAGE_TAG ?= $(shell git rev-parse --short HEAD || echo "latest")
FULL_IMAGE = gcr.io/$(PROJECT_ID)/$(IMAGE_NAME):$(IMAGE_TAG)
LATEST_IMAGE = gcr.io/$(PROJECT_ID)/$(IMAGE_NAME):latest
NAMESPACE = dfi-platform

# Default target
help:
	@echo "DFI Platform v2.0 - Available Commands:"
	@echo ""
	@echo "📦 Setup & Installation:"
	@echo "  make install            - Install dependencies"
	@echo "  make install-dev        - Install dev dependencies"
	@echo "  make setup-gcp          - Setup GCP project"
	@echo ""
	@echo "🧪 Testing:"
	@echo "  make test               - Run all tests with coverage"
	@echo "  make test-unit          - Run unit tests only"
	@echo "  make test-integration   - Run integration tests"
	@echo "  make test-e2e           - Run end-to-end tests"
	@echo "  make test-fast          - Run fast tests only"
	@echo "  make test-watch         - Run tests in watch mode"
	@echo ""
	@echo "🔍 Code Quality:"
	@echo "  make lint               - Run all linters"
	@echo "  make format             - Format code"
	@echo "  make security           - Run security checks"
	@echo "  make pre-commit         - Run all checks before commit"
	@echo ""
	@echo "🐳 Docker:"
	@echo "  make docker-build       - Build Docker image"
	@echo "  make docker-push        - Push to Container Registry"
	@echo "  make docker-run         - Run container locally"
	@echo "  make docker-scan        - Scan image for vulnerabilities"
	@echo "  make docker-clean       - Remove local Docker images"
	@echo ""
	@echo "☸️  Kubernetes:"
	@echo "  make k8s-create-cluster - Create GKE cluster"
	@echo "  make k8s-deploy         - Deploy to Kubernetes"
	@echo "  make k8s-status         - Check deployment status"
	@echo "  make k8s-logs           - View application logs"
	@echo "  make k8s-shell          - Open shell in pod"
	@echo "  make k8s-delete         - Delete deployment"
	@echo "  make k8s-port-forward   - Forward port to local"
	@echo ""
	@echo "🏗️  Terraform:"
	@echo "  make terraform-init     - Initialize Terraform"
	@echo "  make terraform-plan     - Plan infrastructure changes"
	@echo "  make terraform-apply    - Apply infrastructure"
	@echo "  make terraform-destroy  - Destroy infrastructure"
	@echo ""
	@echo "🚀 Deployment:"
	@echo "  make deploy-dev         - Deploy to development"
	@echo "  make deploy-staging     - Deploy to staging"
	@echo "  make deploy-prod        - Deploy to production"
	@echo "  make rollback           - Rollback deployment"
	@echo ""
	@echo "🔧 Utilities:"
	@echo "  make clean              - Clean build artifacts"
	@echo "  make api                - Run API locally"
	@echo "  make docs               - Generate documentation"
	@echo "  make train-model        - Train ML model"
	@echo ""

#############
# SETUP
#############

install:
	@echo "📦 Installing dependencies..."
	pip install --upgrade pip
	pip install -r requirements.txt
	pip install -e .
	@echo "✅ Dependencies installed"

install-dev:
	@echo "📦 Installing dev dependencies..."
	pip install --upgrade pip
	pip install -r requirements.txt
	pip install -r requirements-dev.txt
	pip install -e ".[dev]"
	pre-commit install
	@echo "✅ Dev dependencies installed"

setup-gcp:
	@echo "🌐 Setting up GCP project..."
	gcloud config set project $(PROJECT_ID)
	gcloud config set compute/region $(REGION)
	gcloud config set compute/zone $(ZONE)
	gcloud services enable \
		container.googleapis.com \
		compute.googleapis.com \
		bigquery.googleapis.com \
		cloudbuild.googleapis.com \
		cloudresourcemanager.googleapis.com \
		iam.googleapis.com \
		aiplatform.googleapis.com
	@echo "✅ GCP project configured"

#############
# TESTING
#############

test:
	@echo "🧪 Running all tests..."
	scripts/run_tests.sh all 80
	@echo "✅ Tests completed. Coverage report: htmlcov/index.html"

test-unit:
	@echo "🧪 Running unit tests..."
	pytest tests/unit/ -v --cov=src --cov-report=term-missing

test-integration:
	@echo "🧪 Running integration tests..."
	pytest tests/integration/ -v --cov=src --cov-append

test-e2e:
	@echo "🧪 Running E2E tests..."
	pytest tests/e2e/ -v -s

test-fast:
	@echo "⚡ Running fast tests..."
	pytest tests/unit/ -v -m "not slow" --maxfail=3

test-watch:
	@echo "👀 Running tests in watch mode..."
	ptw --runner "pytest -v"

test-coverage:
	@echo "📊 Generating coverage report..."
	coverage report
	coverage html
	@echo "📂 Coverage report: file://$(PWD)/htmlcov/index.html"

#############
# CODE QUALITY
#############

lint:
	@echo "🔍 Running linters..."
	flake8 src/ tests/ --max-line-length=120
	pylint src/ --rcfile=.pylintrc
	mypy src/ --ignore-missing-imports
	@echo "✅ Linting completed"

format:
	@echo "🎨 Formatting code..."
	black src/ tests/ --line-length=120
	isort src/ tests/ --profile=black
	@echo "✅ Code formatted"

security:
	@echo "🔒 Running security checks..."
	bandit -r src/ -f json -o security-report.json
	safety check --json
	@echo "✅ Security checks completed"

pre-commit: format lint test-unit
	@echo "✅ Pre-commit checks passed"

#############
# DOCKER
#############

docker-build:
	@echo "🐳 Building Docker image..."
	docker build \
		-t $(FULL_IMAGE) \
		-t $(LATEST_IMAGE) \
		-f infrastructure/docker/Dockerfile.api \
		--build-arg PROJECT_ID=$(PROJECT_ID) \
		.
	@echo "✅ Docker image built: $(FULL_IMAGE)"

docker-push: docker-build
	@echo "📤 Pushing Docker image..."
	docker push $(FULL_IMAGE)
	docker push $(LATEST_IMAGE)
	@echo "✅ Image pushed to GCR"

docker-run:
	@echo "🐳 Running Docker container..."
	docker run -it --rm \
		-p 8080:8080 \
		-e GCP_PROJECT_ID=$(PROJECT_ID) \
		-e ENVIRONMENT=development \
		$(LATEST_IMAGE)

docker-scan:
	@echo "🔍 Scanning Docker image..."
	gcloud container images scan $(LATEST_IMAGE)
	@echo "✅ Scan completed"

docker-clean:
	@echo "🧹 Cleaning Docker images..."
	docker rmi $(FULL_IMAGE) $(LATEST_IMAGE) || true
	docker system prune -f
	@echo "✅ Docker cleaned"

#############
# KUBERNETES
#############

k8s-create-cluster:
	@echo "☸️  Creating GKE cluster..."
	gcloud container clusters create $(CLUSTER_NAME) \
		--region=$(REGION) \
		--num-nodes=3 \
		--machine-type=n2-standard-4 \
		--disk-size=50 \
		--enable-autoscaling \
		--min-nodes=3 \
		--max-nodes=20 \
		--enable-autorepair \
		--enable-autoupgrade \
		--enable-ip-alias \
		--network=default \
		--subnetwork=default \
		--enable-cloud-logging \
		--enable-cloud-monitoring \
		--enable-stackdriver-kubernetes \
		--addons=HorizontalPodAutoscaling,HttpLoadBalancing,GcePersistentDiskCsiDriver \
		--workload-pool=$(PROJECT_ID).svc.id.goog \
		--enable-shielded-nodes
	@echo "✅ GKE cluster created"

k8s-get-credentials:
	@echo "🔑 Getting cluster credentials..."
	gcloud container clusters get-credentials $(CLUSTER_NAME) --region=$(REGION)
	kubectl config set-context --current --namespace=$(NAMESPACE)
	@echo "✅ Credentials configured"

k8s-deploy: docker-push k8s-get-credentials
	@echo "🚀 Deploying to Kubernetes..."
	kubectl create namespace $(NAMESPACE) || true
	kubectl apply -f infrastructure/k8s/namespace.yaml
	kubectl apply -f infrastructure/k8s/configmap.yaml
	@echo "⚠️  Please ensure secrets are created before proceeding"
	@read -p "Have you created secrets? (yes/no): " confirm && [ $$confirm = "yes" ] || exit 1
	kubectl apply -f infrastructure/k8s/deployment.yaml
	kubectl apply -f infrastructure/k8s/ingress.yaml
	kubectl rollout status deployment/dfi-platform-api -n $(NAMESPACE) --timeout=5m
	@echo "✅ Deployment completed"

k8s-status:
	@echo "📊 Checking deployment status..."
	kubectl get all -n $(NAMESPACE)
	kubectl get ingress -n $(NAMESPACE)

k8s-logs:
	@echo "📜 Fetching logs..."
	kubectl logs -f -n $(NAMESPACE) -l app=dfi-platform-api --tail=100

k8s-shell:
	@echo "🐚 Opening shell in pod..."
	kubectl exec -it -n $(NAMESPACE) $$(kubectl get pod -n $(NAMESPACE) -l app=dfi-platform-api -o jsonpath='{.items[0].metadata.name}') -- /bin/bash

k8s-port-forward:
	@echo "🔌 Forwarding port 8080..."
	kubectl port-forward -n $(NAMESPACE) svc/dfi-platform-api 8080:80

k8s-delete:
	@echo "🗑️  Deleting deployment..."
	kubectl delete -f infrastructure/k8s/deployment.yaml
	kubectl delete -f infrastructure/k8s/ingress.yaml
	@echo "✅ Deployment deleted"

k8s-describe:
	@echo "ℹ️  Describing resources..."
	kubectl describe deployment dfi-platform-api -n $(NAMESPACE)
	kubectl describe service dfi-platform-api -n $(NAMESPACE)

#############
# TERRAFORM
#############

terraform-init:
	@echo "🏗️  Initializing Terraform..."
	cd infrastructure/terraform && \
	terraform init \
		-backend-config="bucket=$(PROJECT_ID)-terraform-state" \
		-backend-config="prefix=dfi-platform"
	@echo "✅ Terraform initialized"

terraform-plan:
	@echo "📋 Planning infrastructure changes..."
	cd infrastructure/terraform && \
	terraform plan \
		-var="project_id=$(PROJECT_ID)" \
		-var="region=$(REGION)" \
		-out=tfplan
	@echo "✅ Plan created"

terraform-apply: terraform-plan
	@echo "🚀 Applying infrastructure changes..."
	cd infrastructure/terraform && \
	terraform apply tfplan
	@echo "✅ Infrastructure deployed"

terraform-destroy:
	@echo "⚠️  Destroying infrastructure..."
	@read -p "Are you ABSOLUTELY sure? Type 'destroy' to confirm: " confirm && [ $$confirm = "destroy" ] || exit 1
	cd infrastructure/terraform && \
	terraform destroy \
		-var="project_id=$(PROJECT_ID)" \
		-var="region=$(REGION)"
	@echo "✅ Infrastructure destroyed"

terraform-output:
	@echo "📤 Terraform outputs..."
	cd infrastructure/terraform && terraform output

#############
# DEPLOYMENT
#############

deploy-dev: terraform-apply k8s-deploy
	@echo "✅ Deployed to DEVELOPMENT"
	@echo "🌐 API URL: http://dev.dfi-platform.com"

deploy-staging: 
	@echo "🚀 Deploying to STAGING..."
	@read -p "Confirm deployment to staging? (yes/no): " confirm && [ $$confirm = "yes" ] || exit 1
	$(MAKE) docker-push IMAGE_TAG=staging-$(IMAGE_TAG)
	kubectl set image deployment/dfi-platform-api dfi-platform-api=$(FULL_IMAGE) -n $(NAMESPACE)
	kubectl rollout status deployment/dfi-platform-api -n $(NAMESPACE)
	@echo "✅ Deployed to STAGING"

deploy-prod:
	@echo "⚠️  Deploying to PRODUCTION..."
	@echo "This will deploy version: $(IMAGE_TAG)"
	@read -p "Are you ABSOLUTELY sure? Type 'production' to confirm: " confirm && [ $$confirm = "production" ] || exit 1
	$(MAKE) docker-push IMAGE_TAG=prod-$(IMAGE_TAG)
	kubectl set image deployment/dfi-platform-api dfi-platform-api=$(FULL_IMAGE) -n $(NAMESPACE)
	kubectl rollout status deployment/dfi-platform-api -n $(NAMESPACE)
	@echo "✅ Deployed to PRODUCTION"
	@echo "🌐 API URL: https://api.dfi-platform.com"

rollback:
	@echo "⏪ Rolling back deployment..."
	kubectl rollout undo deployment/dfi-platform-api -n $(NAMESPACE)
	kubectl rollout status deployment/dfi-platform-api -n $(NAMESPACE)
	@echo "✅ Rollback completed"

#############
# UTILITIES
#############

clean:
	@echo "🧹 Cleaning build artifacts..."
	rm -rf build/ dist/ *.egg-info
	rm -rf .pytest_cache .mypy_cache htmlcov/ .coverage
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	@echo "✅ Cleaned"

api:
	@echo "🚀 Starting API server locally..."
	python src/api/main.py

docs:
	@echo "📚 Generating documentation..."
	cd docs && mkdocs build
	@echo "✅ Documentation: docs/site/index.html"

train-model:
	@echo "🤖 Training ML model..."
	python src/models/credit_risk/train_sme_model.py \
		--config config/dev/credit_risk_config.yaml
	@echo "✅ Model training completed"

migrate:
	@echo "🗄️  Running database migrations..."
	python scripts/migration/migrate.py
	@echo "✅ Migrations completed"

#############
# CI/CD
#############

ci: lint test security
	@echo "✅ CI pipeline completed"

cd: docker-build docker-push k8s-deploy
	@echo "✅ CD pipeline completed"

all: install lint test docker-build
	@echo "✅ Full build completed"
