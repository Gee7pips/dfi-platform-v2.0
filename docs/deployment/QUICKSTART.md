# Quick Start Guide - DFI Platform v2.0

Get the platform running in under 30 minutes!

## Prerequisites

✅ **GCP Account** with billing enabled  
✅ **gcloud CLI** installed and configured  
✅ **Python 3.10+** installed  
✅ **Docker** installed (optional, for local testing)  
✅ **Terraform 1.5+** installed

## Step 1: Clone Repository (2 minutes)

```bash
git clone https://github.com/your-org/dfi-platform-v2.0.git
cd dfi-platform-v2.0
```

## Step 2: Configure GCP (5 minutes)

```bash
# Set your GCP project
export PROJECT_ID="your-dfi-project"
export REGION="africa-south1"

# Authenticate
gcloud auth login
gcloud config set project $PROJECT_ID

# Enable required APIs
gcloud services enable \
  bigquery.googleapis.com \
  aiplatform.googleapis.com \
  run.googleapis.com \
  storage.googleapis.com \
  pubsub.googleapis.com \
  composer.googleapis.com \
  secretmanager.googleapis.com
```

## Step 3: Deploy Infrastructure with Terraform (10 minutes)

```bash
cd infrastructure/terraform

# Initialize Terraform
terraform init

# Review deployment plan
terraform plan -var="project_id=$PROJECT_ID" -var="region=$REGION"

# Deploy infrastructure
terraform apply -var="project_id=$PROJECT_ID" -var="region=$REGION" -auto-approve

# Note the outputs (BigQuery dataset, Cloud Run URL, etc.)
terraform output
```

**What gets created:**
- BigQuery datasets (dfi_data, dfi_models)
- Cloud Storage buckets (data lake, model artifacts)
- Vertex AI resources (model registry, endpoints)
- Cloud Run service (API)
- IAM service accounts & permissions

## Step 4: Install Python Dependencies (3 minutes)

```bash
cd ../..  # Back to repo root

# Create virtual environment
python3.10 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
pip install -e .
```

## Step 5: Configure Environment (2 minutes)

```bash
# Copy environment template
cp .env.example .env

# Edit with your project details
nano .env

# Required changes:
# PROJECT_ID=your-actual-project-id
# REGION=africa-south1
# API_SECRET_KEY=generate-a-secure-key
```

## Step 6: Load Sample Data (3 minutes)

```bash
# Load sample loan data to BigQuery
python scripts/setup/load_sample_data.py --env dev

# Verify data loaded
bq query --use_legacy_sql=false \
  'SELECT COUNT(*) as total_loans FROM `'$PROJECT_ID'.dfi_data.loans_historical`'
```

## Step 7: Train First Model (5 minutes)

```bash
# Train SME credit risk model
python src/models/credit_risk/train_sme_model.py \
  --config config/dev/credit_risk_config.yaml \
  --training_data $PROJECT_ID.dfi_data.loans_historical

# Model will be saved to Cloud Storage
```

## Step 8: Deploy API (2 minutes)

```bash
# Build Docker container
docker build -t gcr.io/$PROJECT_ID/dfi-api:v1 -f infrastructure/docker/Dockerfile.api .

# Push to Container Registry
docker push gcr.io/$PROJECT_ID/dfi-api:v1

# Deploy to Cloud Run (or use existing from Terraform)
gcloud run deploy dfi-api \
  --image gcr.io/$PROJECT_ID/dfi-api:v1 \
  --region $REGION \
  --platform managed \
  --allow-unauthenticated \
  --set-env-vars PROJECT_ID=$PROJECT_ID,REGION=$REGION
```

## Step 9: Test API (2 minutes)

```bash
# Get API URL
export API_URL=$(gcloud run services describe dfi-api --region $REGION --format='value(status.url)')

# Test health endpoint
curl $API_URL/health

# Test credit scoring endpoint
curl -X POST $API_URL/api/v1/credit/score \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer demo-token" \
  -d '{
    "borrower_id": "SME12345",
    "loan_amount": 500000,
    "loan_purpose": "working_capital",
    "business_age_months": 36,
    "annual_revenue": 2000000,
    "sector": "manufacturing",
    "province": "Gauteng",
    "mobile_money_score": 0.75
  }'
```

**Expected Response:**
```json
{
  "borrower_id": "SME12345",
  "default_probability": 0.1245,
  "risk_rating": "A",
  "recommended_decision": "APPROVE",
  "score_date": "2025-01-15T10:30:00Z",
  "model_version": "sme_credit_risk_v1.0",
  "explanation": {
    "top_factors": [
      {"feature": "business_age_months", "impact": 0.12},
      {"feature": "mobile_money_score", "impact": -0.08}
    ]
  }
}
```

## ✅ Success! Platform is Running

You now have:
- ✅ GCP infrastructure provisioned
- ✅ BigQuery data warehouse with sample data
- ✅ Trained ML model (SME credit risk)
- ✅ Production API deployed on Cloud Run
- ✅ Real-time credit scoring operational

## Next Steps

### For Credit Analysts
→ Read [User Guide: Credit Scoring](../user_guides/CREDIT_ANALYST_GUIDE.md)

### For Data Scientists
→ Explore [Jupyter Notebooks](../../notebooks/)

### For DevOps
→ Review [CI/CD Pipeline](./CI_CD.md)

### For Management
→ View [Business Dashboard Setup](./DASHBOARD_SETUP.md)

## Common Issues & Solutions

### Issue: "Permission denied" when deploying
**Solution:**
```bash
# Grant yourself necessary IAM roles
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="user:your-email@example.com" \
  --role="roles/owner"
```

### Issue: "Quota exceeded" during training
**Solution:**
```bash
# Request quota increase in GCP Console
# Or use smaller dataset for initial testing
```

### Issue: API returns 503 error
**Solution:**
```bash
# Check Cloud Run logs
gcloud run services logs read dfi-api --region $REGION --limit 50

# Restart service
gcloud run services update dfi-api --region $REGION
```

### Issue: Model accuracy is low (<0.70)
**Solution:**
- Increase training data size (minimum 10,000 samples)
- Add more features (mobile money, satellite data)
- Tune hyperparameters using Vertex AI Vizier

## Cost Estimation

**Development Environment:**
- BigQuery: ~$100/month (1TB data, 500GB queries)
- Vertex AI: ~$200/month (10 training runs, 1 endpoint)
- Cloud Run: ~$50/month (low traffic)
- Cloud Storage: ~$30/month (100GB)
- **Total: ~$400/month**

**Production Environment:**
- BigQuery: ~$5,000/month
- Vertex AI: ~$3,500/month
- Cloud Run: ~$1,200/month
- Other: ~$1,500/month
- **Total: ~$11,200/month**

## Support

**Documentation:** [Full docs](../README.md)  
**Issues:** [GitHub Issues](https://github.com/your-org/dfi-platform-v2.0/issues)  
**Email:** tech-support@your-dfi.org

---

**🎉 Congratulations! Your DFI Platform is live!**
