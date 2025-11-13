# Terraform variables for DFI Platform

variable "project_id" {
  description = "GCP Project ID"
  type        = string
}

variable "region" {
  description = "GCP region for resources"
  type        = string
  default     = "africa-south1"
}

variable "environment" {
  description = "Environment (dev, staging, prod)"
  type        = string
  
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "Environment must be dev, staging, or prod."
  }
}

variable "api_version" {
  description = "API Docker image version/tag"
  type        = string
  default     = "latest"
}

variable "api_secret_key" {
  description = "Secret key for API authentication"
  type        = string
  sensitive   = true
}
