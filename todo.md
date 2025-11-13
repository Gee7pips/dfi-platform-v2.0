# DFI Platform v2.0/v3.0 - Production Readiness TODO

This document outlines the comprehensive steps to evolve the DFI Platform from its current MVP state towards a fully production-ready system, integrating the detailed architectural and operational considerations from both the v2.0 framework and the v3.0 continental infrastructure vision.

## Phase 1: Complete Credit Scoring MVP (v2.0 Core)

1.  **BigQuery Data Layer Setup:**
    *   **Define Comprehensive Schema:** Create a detailed BigQuery schema for `dfi_data.loans_historical` that includes all features required by `SMECreditModel.engineer_features`, ensuring correct data types, modes (REQUIRED, NULLABLE), and descriptions.
    *   **Create Dataset & Table:** Use Terraform (`infrastructure/terraform`) or `gcloud bq` commands to provision the `dfi_data` dataset and `loans_historical` table in BigQuery.
    *   **Generate/Acquire Sample Data:** Prepare a substantial, realistic sample dataset (CSV/JSON) for `loans_historical` covering diverse scenarios (e.g., various sectors, mobile money scores, default flags, financial history, alternative data placeholders).
    *   **Load Sample Data:** Implement a script (e.g., `scripts/setup/load_sample_data.py` or a new Python script) to load this sample data into the BigQuery table.
2.  **Model Training & Deployment (Vertex AI):**
    *   **Update Training Script:** Modify `src/models/credit_risk/train_sme_model.py` to read data directly from the `dfi_data.loans_historical` BigQuery table.
    *   **Train Model:** Execute `make train-model` to train the `SMECreditModel` using the prepared BigQuery data.
    *   **Deploy to Vertex AI:** Ensure the `SMECreditModel.deploy_to_vertex_ai` method correctly uploads the trained model artifacts to a Cloud Storage bucket and registers it with Vertex AI Model Registry, specifying the appropriate serving container image.
3.  **API Integration (Credit Scoring):**
    *   **Load Vertex AI Endpoint:** In `src/api/main.py`, implement logic to load the deployed Vertex AI model endpoint (e.g., `aiplatform.Endpoint('projects/PROJECT_ID/locations/REGION/endpoints/ENDPOINT_ID')`) during application startup.
    *   **Replace Mock Logic:** Update the `score_credit_application` endpoint to replace the mock scoring logic with real-time calls to the Vertex AI endpoint for prediction.
    *   **Integrate Explanations:** Use the `SMECreditModel`'s `explain_prediction` method (via the Vertex AI endpoint) to retrieve SHAP values and then pass them to `generate_plain_language_explanation` for human-readable output.
    *   **Robust Error Handling:** Implement comprehensive error handling and retry mechanisms for Vertex AI calls.
4.  **Authentication & Authorization:**
    *   **Production JWT Validation:** Replace the mock `verify_token` in `src/api/main.py` with a production-ready JWT validation mechanism, integrating with GCP Identity Platform, Firebase Authentication, or a custom OAuth 2.0 provider.
    *   **Granular IAM:** Define and apply granular IAM roles for the API's service account to ensure least privilege access to Vertex AI, BigQuery, and other GCP resources.
5.  **Testing:**
    *   **Integration Tests:** Develop robust integration tests for the `/credit/score` endpoint that call the actual deployed Vertex AI model and verify correct responses, including the plain-language explanations.
    *   **Unit Tests:** Ensure existing unit tests for `SMECreditModel` (feature engineering, training, prediction, explanation) are comprehensive.
    *   **End-to-End Tests:** Add end-to-end tests to simulate a full loan application flow, from API request to model prediction and response.

## Phase 2: Expand v2.0 Core Functionality

1.  **Fraud Detection Service:**
    *   **Model Development:** Develop `src/models/fraud/fraud_detection_model.py` using appropriate algorithms (e.g., Isolation Forest, LSTM for time-series, or Graph Neural Networks for transaction networks).
    *   **Feature Engineering:** Implement comprehensive feature engineering for fraud detection, leveraging transaction data, behavioral patterns, and device fingerprints.
    *   **Training & Deployment:** Train and deploy the fraud model to Vertex AI.
    *   **API Integration:** Replace mock logic in `src/api/main.py`'s `detect_fraud` endpoint with real-time calls to the Vertex AI fraud model.
    *   **Real-time Ingestion:** Integrate with Cloud Pub/Sub for real-time transaction ingestion for fraud detection.
2.  **IFRS 9 Compliance Service:**
    *   **Model Development:** Develop PD (Probability of Default), LGD (Loss Given Default), and EAD (Exposure at Default) models (e.g., in `src/models/ifrs9/`).
    *   **Service Logic:** Implement the `calculate_project_ecl` and `TradeFinanceECL` logic (from the framework) in `src/services/ifrs9_service.py` to orchestrate ECL calculations, stage classification, and macroeconomic scenario modeling.
    *   **API Endpoints:** Create API endpoints in `src/api/endpoints/ifrs9.py` for IFRS 9 calculations and regulatory reporting.
3.  **Trade Finance Risk Service:**
    *   **Model Development:** Develop specialized ML models for trade finance, including TBML detection (e.g., invoice mispricing, phantom shipping, network analysis) in `src/models/tbml/`.
    *   **Service Logic:** Implement `src/services/trade_finance_service.py` for trade finance risk scoring and UCP 600 compliance checks (potentially using Document AI for L/C parsing).
    *   **API Endpoints:** Create API endpoints in `src/api/endpoints/trade_finance.py`.
4.  **Data Ingestion Pipelines:**
    *   **Orchestration:** Implement robust data ingestion pipelines using Cloud Composer (Airflow) for orchestrating complex ETL/ELT workflows from various data sources (core banking systems, credit bureaus, alternative data feeds like mobile money APIs, satellite data).
    *   **Data Transformation:** Utilize Dataflow (Apache Beam) for scalable and efficient data transformation.
    *   **Data Quality:** Define clear data contracts, schemas, and implement automated data quality checks (`great-expectations`, `pandera`) within the pipelines.
    *   **Data Lineage:** Ensure data lineage is tracked and discoverable (e.g., using Cloud Data Catalog).

## Phase 3: Production-Grade Infrastructure & MLOps (v2.0 Hardening)

1.  **Secrets Management:**
    *   **GCP Secret Manager Integration:** Integrate GCP Secret Manager for all sensitive credentials (API keys, database passwords, external service tokens).
    *   **Secure Retrieval:** Update Kubernetes deployments (`infrastructure/k8s/secrets.yaml`) and application code to securely retrieve secrets from Secret Manager at runtime.
2.  **Observability:**
    *   **Cloud Monitoring Dashboards:** Configure comprehensive Cloud Monitoring dashboards for API performance (latency, error rates), model inference metrics, and resource utilization of GKE/Cloud Run.
    *   **Cloud Logging & Analytics:** Set up Cloud Logging sinks to BigQuery for audit trails, compliance reporting, and advanced log analytics.
    *   **Alerting:** Implement robust alerting for critical issues (model drift, API errors, infrastructure failures, security incidents) integrated with PagerDuty/Slack.
    *   **Distributed Tracing:** Integrate Cloud Trace for performance monitoring and debugging distributed systems.
3.  **MLOps Automation:**
    *   **CI/CD for ML:** Implement a full CI/CD pipeline (e.g., GitHub Actions, Cloud Build) to automate model retraining, evaluation, versioning, and deployment to Vertex AI. This should include automated fairness testing and drift detection.
    *   **Continuous Model Monitoring:** Set up continuous model monitoring (data drift, concept drift, performance degradation) using Vertex AI Model Monitoring or tools like Evidently/Alibi-Detect, triggering alerts and potentially automated retraining pipelines.
    *   **Vertex AI Feature Store:** Implement a Vertex AI Feature Store for consistent feature serving across training and inference for all models.
4.  **Scalability & Resilience:**
    *   **GKE/Cloud Run Optimization:** Optimize GKE cluster configuration (node pools, autoscaling policies, resource requests/limits) and Cloud Run service settings for optimal performance and cost.
    *   **Disaster Recovery:** Implement multi-zone and potentially multi-region deployment for high availability and disaster recovery (meeting RTO/RPO targets from framework).
    *   **API Caching:** Configure API caching (e.g., Redis via Cloud Memorystore) for frequently accessed data to reduce latency and load.
5.  **Security Hardening:**
    *   **Network Security:** Implement VPC Service Controls to create security perimeters around sensitive data and services.
    *   **WAF/DDoS Protection:** Deploy Cloud Armor for Web Application Firewall (WAF) and DDoS protection for API endpoints.
    *   **Encryption:** Ensure all data is encrypted at rest (Cloud KMS with Customer-Managed Encryption Keys - CMEK) and in transit (TLS 1.3).
    *   **Regular Audits:** Conduct regular security audits and vulnerability scanning (`make security`) and integrate into CI/CD.

## Phase 4: Laying Foundations for v3.0 (Continental Infrastructure)

1.  **Data Interoperability (PADIL):**
    *   **CDM Formalization:** Begin formalizing Canonical Data Models (CDMs) for key financial entities (Customer360, LoanInstrument, TradeTransaction) in BigQuery, aligning with ISO 20022 and FIBO standards.
    *   **GraphQL API Gateway Prototype:** Design and prototype a GraphQL API gateway for secure, standardized cross-DFI data access.
2.  **Data Provenance & Auditability:**
    *   **Blockchain Prototype:** Research and prototype a blockchain-based provenance ledger (e.g., Hyperledger Fabric) to immutably log all data access, transfers, and model predictions.
    *   **Integration:** Integrate this ledger with Cloud Audit Logs and API calls to ensure every data operation is recorded.
3.  **Synthetic Data Sandbox:**
    *   **GAN/VAE Research:** Investigate and prototype Generative Adversarial Networks (GANs) or Variational Autoencoders (VAEs) for generating privacy-preserving synthetic data for model training and regulatory sandboxes.
    *   **Differential Privacy:** Implement differential privacy guarantees to ensure data privacy.
4.  **Cross-Border Data Gateway (CBDG):**
    *   **Compliance Rules Engine:** Design and prototype a Compliance Rules Engine to automate Transfer Impact Assessments (TIAs) and enforce data localization/transfer regulations.
    *   **Regional Gateway Components:** Develop regional gateway components for compliant real-time data sharing.
5.  **Pan-African Model Registry (PAMR):**
    *   **Model Card Extension:** Extend Vertex AI Model Registry usage to include comprehensive Model Cards (as described in v3.0) for all deployed models, detailing performance, bias, and limitations.
    *   **Regulator Portal Prototype:** Develop a prototype for a "Regulator Portal" (read-only dashboard) to access model metadata and audit trails.
6.  **Bias & Fairness Auditing (Advanced):**
    *   **Automated Fairness Suite:** Implement the automated fairness testing suite (e.g., using AIF360) for all production models, covering disparate impact, equalized odds, and calibration.
    *   **Mitigation Strategies:** Integrate bias detection and mitigation strategies (re-weighting, adversarial debiasing) into the CI/CD pipeline, potentially blocking deployment if fairness thresholds are not met.
7.  **LLM Governance Layer:**
    *   **Prompt Firewall:** If Large Language Models are to be integrated, design and implement the Prompt Firewall (for injection defense and PII redaction).
    *   **Hallucination Detection:** Implement Hallucination Detection components to ensure LLM outputs are grounded in facts.
    *   **Confidence-Based Routing:** Develop confidence-based routing for LLM outputs to ensure human oversight where needed.