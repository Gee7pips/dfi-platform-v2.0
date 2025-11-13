# DFI Platform v2.0 - Complete Deployment Guide

## 🎯 Overview

This guide provides step-by-step instructions for deploying the DFI Platform to Google Cloud Platform (GCP) using containerized microservices on Google Kubernetes Engine (GKE).

**Deployment Options:**
- **Option 1**: Quick Deploy (30 minutes) - Automated deployment with Make commands
- **Option 2**: Manual Deploy (2 hours) - Step-by-step with full control
- **Option 3**: Terraform-Only (45 minutes) - Infrastructure as Code only

---

## 📋 Prerequisites

### Required Tools

```bash
# Check versions
gcloud --version      # Google Cloud SDK 400.0.0+
kubectl version       # Kubernetes CLI 1.25+
terraform --version   # Terraform 1.5+
docker --version      # Docker 20.10+
make --version        # GNU Make 4.0+
python --version      # Python 3.9+
```

### GCP Requirements

1. **GCP Project** with billing enabled
2. **Required APIs** enabled:
   - Container Registry API
   - Kubernetes Engine API
   - Compute Engine API
   - Cloud Build API
   - BigQuery API
   - Vertex AI API
   - Secret Manager API

3. **IAM Permissions**:
   - `roles/owner` OR combination of:
     - `roles/container.admin`
     - `roles/iam.serviceAccountAdmin`
     - `roles/compute.networkAdmin`
     - `roles/bigquery.admin`
     - `roles/storage.admin`

4. **Resources**:
   - Sufficient quota for:
     - 3-20 n2-standard-4 VMs (12-80 vCPUs)
     - 500GB persistent disk
     - 1 external IP address

---

## 🚀 OPTION 1: Quick Deploy (30 Minutes)

### Step 1: Initial Setup (5 min)

```bash
# Clone and navigate to project
cd dfi-platform-v2.0

# Set your GCP project
export PROJECT_ID="your-gcp-project-id"
export REGION="africa-south1"

# Configure GCP
gcloud config set project $PROJECT_ID
gcloud config set compute/region $REGION

# Install dependencies
make install
make install-dev
```

### Step 2: Setup GCP Project (10 min)

```bash
# Enable all required APIs and configure project
make setup-gcp

# This will:
# - Enable Container Registry, GKE, BigQuery, Vertex AI
# - Set default region to africa-south1
# - Create service accounts
```

### Step 3: Deploy Infrastructure & Application (15 min)

```bash
# One-command deployment (development environment)
make deploy-dev

# This will:
# 1. Initialize Terraform
# 2. Create GCP infrastructure (BigQuery, GCS, Vertex AI)
# 3. Build Docker image
# 4. Push to Container Registry
# 5. Create GKE cluster
# 6. Deploy application to Kubernetes
# 7. Setup monitoring and logging

# Monitor deployment
make k8s-status

# View logs
make k8s-logs
```

### Step 4: Configure Secrets

```bash
# Create secrets from template
cd infrastructure/k8s

# Generate JWT secret
export JWT_SECRET=$(openssl rand -hex 32)

# Generate encryption key
export ENCRYPTION_KEY=$(openssl rand -base64 32)

# Create Kubernetes secrets
kubectl create secret generic dfi-platform-secrets \
  --from-literal=jwt-secret=$JWT_SECRET \
  --from-literal=encryption-key=$ENCRYPTION_KEY \
  --from-literal=db-password="your-db-password" \
  --namespace=dfi-platform

# Apply secrets
kubectl apply -f secrets.yaml
```

### Step 5: Verify Deployment

```bash
# Check all resources
kubectl get all -n dfi-platform

# Get external IP
kubectl get ingress -n dfi-platform

# Test API
curl http://<EXTERNAL-IP>/health
```

**🎉 Done! Your platform is now running.**

---

## 🔧 OPTION 2: Manual Deploy (2 Hours)

### Phase 1: Infrastructure Setup (45 min)

#### 1.1 Create GKE Cluster

```bash
# Create production-grade GKE cluster
gcloud container clusters create dfi-platform-cluster \
  --region=africa-south1 \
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
  --workload-pool=$PROJECT_ID.svc.id.goog \
  --enable-shielded-nodes

# Get credentials
gcloud container clusters get-credentials dfi-platform-cluster --region=africa-south1
```

#### 1.2 Deploy Terraform Infrastructure

```bash
cd infrastructure/terraform

# Initialize Terraform
terraform init \
  -backend-config="bucket=$PROJECT_ID-terraform-state" \
  -backend-config="prefix=dfi-platform"

# Create plan
terraform plan \
  -var="project_id=$PROJECT_ID" \
  -var="region=africa-south1" \
  -out=tfplan

# Apply
terraform apply tfplan
```

This creates:
- BigQuery datasets and tables
- GCS buckets for models and data
- Vertex AI Feature Store
- Service accounts with IAM bindings
- Cloud SQL instance (if configured)

### Phase 2: Application Deployment (45 min)

#### 2.1 Build and Push Docker Image

```bash
# Build API image
docker build \
  -t gcr.io/$PROJECT_ID/dfi-platform-api:v1.0 \
  -f infrastructure/docker/Dockerfile.api \
  --build-arg PROJECT_ID=$PROJECT_ID \
  .

# Push to GCR
docker push gcr.io/$PROJECT_ID/dfi-platform-api:v1.0

# Tag as latest
docker tag gcr.io/$PROJECT_ID/dfi-platform-api:v1.0 gcr.io/$PROJECT_ID/dfi-platform-api:latest
docker push gcr.io/$PROJECT_ID/dfi-platform-api:latest
```

#### 2.2 Deploy Kubernetes Resources

```bash
cd infrastructure/k8s

# 1. Create namespace
kubectl apply -f namespace.yaml

# 2. Create ConfigMaps
kubectl apply -f configmap.yaml

# 3. Create Secrets (see section below)
# Edit secrets.yaml.template with actual values
cp secrets.yaml.template secrets.yaml
# Edit secrets.yaml with your values
kubectl apply -f secrets.yaml

# 4. Deploy application
kubectl apply -f deployment.yaml

# 5. Setup ingress
kubectl apply -f ingress.yaml
```

#### 2.3 Configure Secrets

```bash
# Generate secure secrets
JWT_SECRET=$(openssl rand -hex 32)
ENCRYPTION_KEY=$(openssl rand -base64 32)
DB_PASSWORD=$(openssl rand -base64 24)

# Create secrets
kubectl create secret generic dfi-platform-secrets \
  --from-literal=jwt-secret=$JWT_SECRET \
  --from-literal=encryption-key=$ENCRYPTION_KEY \
  --from-literal=db-password=$DB_PASSWORD \
  --from-literal=api-key=$(openssl rand -hex 16) \
  --namespace=dfi-platform

# Create GCP service account secret
kubectl create secret generic gcp-service-account-key \
  --from-file=key.json=/path/to/service-account-key.json \
  --namespace=dfi-platform

# Create TLS certificate (for HTTPS)
kubectl create secret tls dfi-platform-tls \
  --cert=/path/to/tls.crt \
  --key=/path/to/tls.key \
  --namespace=dfi-platform
```

### Phase 3: Verification & Testing (30 min)

#### 3.1 Check Deployment Status

```bash
# View all resources
kubectl get all -n dfi-platform

# Check pod status
kubectl get pods -n dfi-platform -w

# View deployment details
kubectl describe deployment dfi-platform-api -n dfi-platform

# Check HPA status
kubectl get hpa -n dfi-platform

# View ingress
kubectl get ingress -n dfi-platform
```

#### 3.2 Test API Endpoints

```bash
# Get external IP
EXTERNAL_IP=$(kubectl get ingress dfi-platform-ingress -n dfi-platform -o jsonpath='{.status.loadBalancer.ingress[0].ip}')

# Test health endpoint
curl http://$EXTERNAL_IP/health

# Test with authentication
# 1. Login
TOKEN=$(curl -X POST http://$EXTERNAL_IP/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"test_user","password":"test_password"}' \
  | jq -r '.access_token')

# 2. Test prediction endpoint
curl -X POST http://$EXTERNAL_IP/api/v1/predict \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "annual_revenue": 5000000,
    "years_in_business": 8,
    "debt_to_equity": 1.2,
    "current_ratio": 2.1,
    "profit_margin": 0.18,
    "industry_sector": "Manufacturing",
    "region": "Gauteng",
    "previous_defaults": 0,
    "loan_amount": 800000,
    "loan_term_months": 36
  }'
```

#### 3.3 Monitor Logs

```bash
# Application logs
kubectl logs -f -n dfi-platform -l app=dfi-platform-api

# View logs from specific pod
kubectl logs -n dfi-platform <pod-name>

# View events
kubectl get events -n dfi-platform --sort-by='.lastTimestamp'
```

---

## 🏗️ OPTION 3: Terraform-Only Deploy (45 min)

### Step 1: Configure Terraform

```bash
cd infrastructure/terraform

# Copy example tfvars
cp terraform.tfvars.example terraform.tfvars

# Edit with your values
vim terraform.tfvars
```

**terraform.tfvars:**
```hcl
project_id = "your-gcp-project-id"
region     = "africa-south1"
environment = "production"

# GKE Configuration
gke_cluster_name = "dfi-platform-cluster"
gke_node_count   = 3
gke_machine_type = "n2-standard-4"

# BigQuery Configuration
bigquery_dataset_id = "dfi_platform"
bigquery_location   = "africa-south1"

# Model Configuration
model_bucket_name = "dfi-platform-models"
```

### Step 2: Deploy

```bash
# Initialize
terraform init

# Plan
terraform plan -out=tfplan

# Apply
terraform apply tfplan
```

### Step 3: Get Outputs

```bash
# View all outputs
terraform output

# Get specific values
CLUSTER_NAME=$(terraform output -raw gke_cluster_name)
BIGQUERY_DATASET=$(terraform output -raw bigquery_dataset_id)
MODEL_BUCKET=$(terraform output -raw model_bucket_name)
```

---

## 🔐 Security Configuration

### 1. Enable Cloud Armor

```bash
# Create security policy
gcloud compute security-policies create dfi-platform-armor-policy \
  --description="DFI Platform security policy"

# Add rate limiting rule
gcloud compute security-policies rules create 1000 \
  --security-policy=dfi-platform-armor-policy \
  --expression="true" \
  --action=rate-based-ban \
  --rate-limit-threshold-count=1000 \
  --rate-limit-threshold-interval-sec=60 \
  --ban-duration-sec=600 \
  --conform-action=allow \
  --exceed-action=deny-429

# Apply to backend service
gcloud compute backend-services update <backend-service-name> \
  --security-policy=dfi-platform-armor-policy
```

### 2. Enable Workload Identity

```bash
# Create GCP service account
gcloud iam service-accounts create dfi-platform-sa \
  --display-name="DFI Platform Service Account"

# Grant permissions
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:dfi-platform-sa@$PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/bigquery.dataEditor"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:dfi-platform-sa@$PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/aiplatform.user"

# Bind to K8s service account
gcloud iam service-accounts add-iam-policy-binding \
  dfi-platform-sa@$PROJECT_ID.iam.gserviceaccount.com \
  --role=roles/iam.workloadIdentityUser \
  --member="serviceAccount:$PROJECT_ID.svc.id.goog[dfi-platform/dfi-platform-sa]"
```

### 3. Network Policies

```bash
# Network policies are already defined in namespace.yaml
# They restrict pod-to-pod communication

# Verify network policies
kubectl get networkpolicies -n dfi-platform

# Test network isolation
kubectl run test-pod --image=alpine --rm -it -- /bin/sh
```

---

## 📊 Monitoring & Observability

### 1. Cloud Monitoring

```bash
# View metrics in Cloud Console
# https://console.cloud.google.com/monitoring

# Create custom dashboards
# Import dashboard JSON from infrastructure/monitoring/dashboard.json
```

### 2. Cloud Logging

```bash
# View logs
gcloud logging read "resource.type=k8s_container AND resource.labels.namespace_name=dfi-platform" \
  --limit=50 \
  --format=json

# Create log-based metrics
gcloud logging metrics create api_errors \
  --description="Count of API errors" \
  --log-filter='resource.type="k8s_container"
    resource.labels.namespace_name="dfi-platform"
    severity="ERROR"'
```

### 3. Prometheus Metrics

```bash
# Port-forward to Prometheus
kubectl port-forward -n dfi-platform svc/dfi-platform-api 9090:9090

# Access metrics at http://localhost:9090/metrics
```

---

## 🔄 CI/CD Pipeline

### GitHub Actions Workflow

The `.github/workflows/cd.yml` automates:

1. **Build**: Build Docker image
2. **Test**: Run test suite
3. **Security**: Scan for vulnerabilities
4. **Deploy**: Deploy to GKE

**Trigger deployment:**
```bash
git tag -a v1.0.0 -m "Release v1.0.0"
git push origin v1.0.0
```

### Manual Deployment Commands

```bash
# Development
make deploy-dev

# Staging
make deploy-staging

# Production (requires confirmation)
make deploy-prod
```

---

## 🔧 Troubleshooting

### Pods Not Starting

```bash
# Check pod status
kubectl describe pod <pod-name> -n dfi-platform

# Common issues:
# 1. Image pull error - check GCR permissions
# 2. CrashLoopBackOff - check application logs
# 3. Pending - check resource quotas
```

### Ingress Not Working

```bash
# Check ingress status
kubectl describe ingress dfi-platform-ingress -n dfi-platform

# Check backend service
kubectl get backendconfig -n dfi-platform

# Verify SSL certificate
kubectl describe managedcertificate dfi-platform-cert -n dfi-platform
```

### High Memory Usage

```bash
# Check resource usage
kubectl top pods -n dfi-platform

# Adjust resource limits in deployment.yaml
# Then redeploy
kubectl apply -f infrastructure/k8s/deployment.yaml
```

---

## 📈 Scaling

### Manual Scaling

```bash
# Scale replicas
kubectl scale deployment dfi-platform-api --replicas=10 -n dfi-platform

# Scale node pool
gcloud container clusters resize dfi-platform-cluster \
  --num-nodes=5 \
  --region=africa-south1
```

### Auto-Scaling (Already Configured)

- **HPA**: Scales pods based on CPU/memory/custom metrics
- **Cluster Autoscaler**: Scales nodes automatically
- **Vertical Pod Autoscaler**: Adjusts resource requests

---

## 💰 Cost Optimization

### Current Costs (Estimated)

**Development Environment:**
- GKE Cluster (3 x n2-standard-4): $240/month
- Load Balancer: $18/month
- Persistent Disks: $25/month
- **Total: ~$285/month**

**Production Environment:**
- GKE Cluster (10 x n2-standard-4): $800/month
- Load Balancer: $18/month
- Cloud SQL: $150/month
- BigQuery: $50/month
- **Total: ~$1,020/month**

### Cost Reduction Tips

1. **Use Preemptible Nodes**: 60-80% cost reduction
   ```bash
   gcloud container node-pools create preemptible-pool \
     --cluster=dfi-platform-cluster \
     --preemptible \
     --machine-type=n2-standard-4 \
     --num-nodes=3
   ```

2. **Enable Committed Use Discounts**: 37-55% discount
3. **Use Spot VMs**: Up to 91% discount
4. **Schedule Non-Critical Workloads**: Run training jobs during off-peak hours

---

## 🔄 Backup & Disaster Recovery

### Backup Strategy

```bash
# Backup Kubernetes resources
kubectl get all --all-namespaces -o yaml > k8s-backup-$(date +%F).yaml

# Backup Terraform state
gsutil cp gs://$PROJECT_ID-terraform-state/dfi-platform/default.tfstate \
  ./backups/terraform-state-$(date +%F).tfstate

# Backup BigQuery datasets
bq extract --destination_format=AVRO \
  dfi_platform.loan_applications \
  gs://dfi-platform-backups/bigquery/loan_applications-$(date +%F)/*.avro
```

### Disaster Recovery

```bash
# Restore from backup
kubectl apply -f k8s-backup-2024-01-15.yaml

# Restore Terraform state
gsutil cp ./backups/terraform-state-2024-01-15.tfstate \
  gs://$PROJECT_ID-terraform-state/dfi-platform/default.tfstate

# Restore BigQuery data
bq load --source_format=AVRO \
  dfi_platform.loan_applications \
  gs://dfi-platform-backups/bigquery/loan_applications-2024-01-15/*.avro
```

---

## 📞 Support

For deployment issues:
1. Check logs: `make k8s-logs`
2. Review documentation: `/docs`
3. Open GitHub issue
4. Contact: platform-support@dfi-platform.com

---

## ✅ Post-Deployment Checklist

- [ ] All pods running
- [ ] Ingress has external IP
- [ ] Health endpoint responding
- [ ] Authentication working
- [ ] Prediction API functional
- [ ] Monitoring dashboards accessible
- [ ] Logs flowing to Cloud Logging
- [ ] Backups configured
- [ ] Alerts configured
- [ ] Documentation updated

**🎉 Deployment Complete!**
