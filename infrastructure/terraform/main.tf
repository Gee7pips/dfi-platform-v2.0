# DFI Platform Infrastructure
# Complete GCP setup for BigQuery, Vertex AI, Cloud Run, Storage

terraform {
  required_version = ">= 1.5.0"
  
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
  
  backend "gcs" {
    # Configure with: terraform init -backend-config="bucket=your-terraform-state-bucket"
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# Enable required APIs
resource "google_project_service" "required_apis" {
  for_each = toset([
    "bigquery.googleapis.com",
    "aiplatform.googleapis.com",
    "run.googleapis.com",
    "storage.googleapis.com",
    "pubsub.googleapis.com",
    "composer.googleapis.com",
    "secretmanager.googleapis.com",
    "cloudkms.googleapis.com",
    "dlp.googleapis.com",
    "monitoring.googleapis.com",
    "logging.googleapis.com",
  ])
  
  project = var.project_id
  service = each.value
  
  disable_on_destroy = false
}

# BigQuery datasets
resource "google_bigquery_dataset" "dfi_data" {
  dataset_id                  = "dfi_data"
  friendly_name               = "DFI Loan and Transaction Data"
  description                 = "Historical loan data, transactions, customer information"
  location                    = var.region
  default_table_expiration_ms = null
  
  access {
    role          = "OWNER"
    user_by_email = google_service_account.dfi_service_account.email
  }
  
  labels = {
    environment = var.environment
    purpose     = "data-warehouse"
  }
  
  depends_on = [google_project_service.required_apis]
}

resource "google_bigquery_dataset" "dfi_models" {
  dataset_id    = "dfi_models"
  friendly_name = "ML Model Predictions and Metrics"
  description   = "Model predictions, performance metrics, monitoring data"
  location      = var.region
  
  access {
    role          = "OWNER"
    user_by_email = google_service_account.dfi_service_account.email
  }
  
  labels = {
    environment = var.environment
    purpose     = "ml-serving"
  }
  
  depends_on = [google_project_service.required_apis]
}

# Cloud Storage buckets
resource "google_storage_bucket" "data_lake" {
  name          = "${var.project_id}-data-lake"
  location      = var.region
  force_destroy = false
  
  uniform_bucket_level_access = true
  
  versioning {
    enabled = true
  }
  
  lifecycle_rule {
    action {
      type = "SetStorageClass"
      storage_class = "NEARLINE"
    }
    condition {
      age = 90
    }
  }
  
  lifecycle_rule {
    action {
      type = "SetStorageClass"
      storage_class = "COLDLINE"
    }
    condition {
      age = 365
    }
  }
  
  labels = {
    environment = var.environment
    purpose     = "data-lake"
  }
}

resource "google_storage_bucket" "model_artifacts" {
  name          = "${var.project_id}-models"
  location      = var.region
  force_destroy = false
  
  uniform_bucket_level_access = true
  
  versioning {
    enabled = true
  }
  
  labels = {
    environment = var.environment
    purpose     = "ml-artifacts"
  }
}

# Service Account for DFI Platform
resource "google_service_account" "dfi_service_account" {
  account_id   = "dfi-platform-sa"
  display_name = "DFI Platform Service Account"
  description  = "Service account for DFI Platform operations"
}

# IAM roles for service account
resource "google_project_iam_member" "dfi_sa_roles" {
  for_each = toset([
    "roles/bigquery.dataEditor",
    "roles/bigquery.jobUser",
    "roles/storage.objectAdmin",
    "roles/aiplatform.user",
    "roles/logging.logWriter",
    "roles/monitoring.metricWriter",
  ])
  
  project = var.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.dfi_service_account.email}"
}

# Cloud Run service for API
resource "google_cloud_run_service" "dfi_api" {
  name     = "dfi-api"
  location = var.region
  
  template {
    spec {
      service_account_name = google_service_account.dfi_service_account.email
      
      containers {
        image = "gcr.io/${var.project_id}/dfi-api:${var.api_version}"
        
        ports {
          container_port = 8080
        }
        
        resources {
          limits = {
            cpu    = "2"
            memory = "2Gi"
          }
        }
        
        env {
          name  = "PROJECT_ID"
          value = var.project_id
        }
        
        env {
          name  = "REGION"
          value = var.region
        }
        
        env {
          name  = "ENVIRONMENT"
          value = var.environment
        }
        
        env {
          name = "API_SECRET_KEY"
          value_from {
            secret_key_ref {
              name = google_secret_manager_secret.api_secret.secret_id
              key  = "latest"
            }
          }
        }
      }
      
      timeout_seconds = 300
    }
    
    metadata {
      annotations = {
        "autoscaling.knative.dev/minScale" = var.environment == "prod" ? "2" : "0"
        "autoscaling.knative.dev/maxScale" = var.environment == "prod" ? "100" : "10"
      }
    }
  }
  
  traffic {
    percent         = 100
    latest_revision = true
  }
  
  depends_on = [google_project_service.required_apis]
}

# Cloud Run IAM - Allow public access (adjust for production)
resource "google_cloud_run_service_iam_member" "public_access" {
  service  = google_cloud_run_service.dfi_api.name
  location = google_cloud_run_service.dfi_api.location
  role     = "roles/run.invoker"
  member   = var.environment == "prod" ? "serviceAccount:${google_service_account.dfi_service_account.email}" : "allUsers"
}

# Secret Manager for sensitive data
resource "google_secret_manager_secret" "api_secret" {
  secret_id = "api-secret-key"
  
  replication {
    automatic = true
  }
  
  labels = {
    environment = var.environment
  }
  
  depends_on = [google_project_service.required_apis]
}

resource "google_secret_manager_secret_version" "api_secret_version" {
  secret      = google_secret_manager_secret.api_secret.id
  secret_data = var.api_secret_key
}

# KMS for encryption
resource "google_kms_key_ring" "dfi_keyring" {
  name     = "dfi-keyring"
  location = var.region
  
  depends_on = [google_project_service.required_apis]
}

resource "google_kms_crypto_key" "dfi_key" {
  name     = "dfi-encryption-key"
  key_ring = google_kms_key_ring.dfi_keyring.id
  
  rotation_period = "7776000s" # 90 days
  
  lifecycle {
    prevent_destroy = true
  }
}

# Pub/Sub topic for streaming data
resource "google_pubsub_topic" "loan_applications" {
  name = "loan-applications"
  
  labels = {
    environment = var.environment
    purpose     = "data-ingestion"
  }
  
  depends_on = [google_project_service.required_apis]
}

resource "google_pubsub_subscription" "loan_applications_sub" {
  name  = "loan-applications-sub"
  topic = google_pubsub_topic.loan_applications.name
  
  ack_deadline_seconds = 20
  
  retry_policy {
    minimum_backoff = "10s"
    maximum_backoff = "600s"
  }
}

# Monitoring - Uptime check
resource "google_monitoring_uptime_check_config" "api_uptime" {
  display_name = "DFI API Uptime Check"
  timeout      = "10s"
  period       = "60s"
  
  http_check {
    path           = "/health"
    port           = 443
    use_ssl        = true
    validate_ssl   = true
  }
  
  monitored_resource {
    type = "uptime_url"
    labels = {
      project_id = var.project_id
      host       = google_cloud_run_service.dfi_api.status[0].url
    }
  }
}

# Outputs
output "api_url" {
  value       = google_cloud_run_service.dfi_api.status[0].url
  description = "URL of the deployed API"
}

output "bigquery_dataset" {
  value       = google_bigquery_dataset.dfi_data.dataset_id
  description = "BigQuery dataset for loan data"
}

output "data_lake_bucket" {
  value       = google_storage_bucket.data_lake.name
  description = "Cloud Storage bucket for data lake"
}

output "model_artifacts_bucket" {
  value       = google_storage_bucket.model_artifacts.name
  description = "Cloud Storage bucket for ML model artifacts"
}

output "service_account_email" {
  value       = google_service_account.dfi_service_account.email
  description = "Service account email for DFI Platform"
}
