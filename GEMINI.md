# DFI Platform - Gemini CLI Context

This `GEMINI.md` file provides a comprehensive overview of the DFI Platform project, serving as instructional context for future interactions with the Gemini CLI.

## Project Overview

The DFI Platform is an ambitious, AI-powered system designed to revolutionize risk management, compliance, and lending operations for African Development Finance Institutions (DFIs). It is built as a cloud-native solution, primarily leveraging Google Cloud Platform (GCP) services.

**The single source of truth for this project is the document 'docs/Africa_DFI_Digital_Framework_2025-2030.md (1).cac' and its strategic addendum 'docs/STRATEGIC_ADDENDUM_Continental_Infrastructure.md (1).cac'.** These documents describe an AI-powered risk and compliance framework for African DFIs using GCP and Firebase, with a 24-month phased rollout and a design for Pan-African regulatory compliance. **This project is built for GCP and Firebase, so use the Gemini extensions for these platforms.**

The project is structured around two key strategic frameworks:

1.  **DFI Digital Risk & Compliance Framework (v2.0):** Focuses on modernizing a single DFI's operations through AI-driven credit risk assessment, fraud detection, IFRS 9 compliance, trade finance risk management, and automated regulatory reporting.
2.  **Continental Infrastructure Addendum (v3.0):** Envisions expanding the v2.0 framework into a pan-African "African Financial Sovereignty Platform," emphasizing data interoperability, blockchain-anchored provenance, synthetic data sandboxes, and continental AI/model governance.

### Main Technologies

*   **Language:** Python (3.10+)
*   **API Framework:** FastAPI, Uvicorn, Pydantic
*   **Cloud Platform:** Google Cloud Platform (GCP) - BigQuery, Vertex AI, Cloud Run, Google Kubernetes Engine (GKE), Cloud Composer, Cloud Storage, Pub/Sub, Cloud KMS, Secret Manager, Document AI.
*   **Machine Learning:** XGBoost, Scikit-learn, TensorFlow, PyTorch, Pandas, NumPy.
*   **MLOps:** MLflow, Evidently, Alibi-Detect, SHAP.
*   **Data Processing:** Apache Beam, Dask, PyArrow.
*   **Infrastructure as Code:** Terraform.
*   **Containerization/Orchestration:** Docker, Kubernetes.
*   **Database/Caching:** PostgreSQL (via SQLAlchemy), Redis.
*   **Observability:** Prometheus, OpenCensus, Structlog.

### Architecture Highlights

The platform follows a microservices-oriented architecture, with distinct layers for:
*   **Client Applications:** Web Dashboard, Mobile App, Core Banking, Third-Party Systems.
*   **API Gateway:** Cloud Run (or GKE Ingress) for authentication, rate limiting, routing.
*   **Application Services:** Credit Scoring, Fraud Detection, Compliance & Reporting.
*   **ML Models Layer:** Vertex AI for model training, serving, and monitoring (SME Credit Risk, TBML, IFRS 9).
*   **Data Layer:** BigQuery for analytical workloads, Vertex AI Feature Store, Model Registry.
*   **Data Ingestion Layer:** Cloud Pub/Sub, Dataflow, Cloud Composer (Airflow) for batch and streaming data.

## Building and Running

The project utilizes a comprehensive `Makefile` to automate various development, testing, and deployment tasks.

### Key `make` Commands:

*   **Setup:**
    *   `make install`: Install Python dependencies.
    *   `make install-dev`: Install development dependencies and pre-commit hooks.
    *   `make setup-gcp`: Configure GCP project and enable necessary APIs.
*   **Testing:**
    *   `make test`: Run all tests with coverage.
    *   `make test-unit`: Run unit tests.
    *   `make test-integration`: Run integration tests.
    *   `make test-e2e`: Run end-to-end tests.
*   **Code Quality & Security:**
    *   `make lint`: Run linters (flake8, pylint, mypy).
    *   `make format`: Format code (black, isort).
    *   `make security`: Run security checks (bandit, safety).
    *   `make pre-commit`: Run all checks before commit.
*   **Docker:**
    *   `make docker-build`: Build the Docker image for the API.
    *   `make docker-push`: Push the Docker image to Google Container Registry (GCR).
    *   `make docker-run`: Run the API container locally.
*   **Kubernetes (GKE):**
    *   `make k8s-create-cluster`: Create a GKE cluster.
    *   `make k8s-deploy`: Deploy the application to Kubernetes.
    *   `make k8s-status`: Check Kubernetes deployment status.
    *   `make k8s-logs`: View application logs in Kubernetes.
*   **Terraform:**
    *   `make terraform-init`: Initialize Terraform.
    *   `make terraform-plan`: Plan infrastructure changes.
    *   `make terraform-apply`: Apply infrastructure changes to GCP.
*   **Deployment:**
    *   `make deploy-dev`: Deploy to the development environment (combines Terraform and Kubernetes deployment).
    *   `make deploy-staging`: Deploy to staging.
    *   `make deploy-prod`: Deploy to production.
*   **Utilities:**
    *   `make api`: Run the FastAPI server locally.
    *   `make docs`: Generate project documentation.
    *   `make train-model`: Train the ML model (e.g., SME credit risk model).
    *   `make migrate`: Run database migrations.

## Development Conventions

The project adheres to high standards for code quality, testing, and MLOps practices:

*   **Code Quality:** Enforced through automated linting, formatting, and type checking.
*   **Testing:** Comprehensive testing strategy covering unit, integration, and end-to-end tests.
*   **Security:** Regular static analysis for security vulnerabilities.
*   **MLOps:** Emphasis on model versioning, continuous monitoring (drift detection, performance degradation), explainability (SHAP), and fairness auditing. Vertex AI Pipelines are used for automated model training and deployment.
*   **Infrastructure as Code:** All GCP infrastructure is defined and managed using Terraform for reproducibility and consistency.
*   **Containerization:** Services are containerized using Docker for consistent environments across development and deployment.
*   **Regulatory Compliance:** Core design principle, with explicit mechanisms for data sovereignty, immutable audit trails, and "Regulation as Code" implementations (e.g., affordability circuit breakers, plain-language explanations).

This `GEMINI.md` will be used as a primary reference for understanding the project's context in future interactions.
