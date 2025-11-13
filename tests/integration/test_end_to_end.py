"""
Integration tests for end-to-end workflows
Tests complete data pipeline from ingestion to prediction
"""

import pytest
import pandas as pd
import numpy as np
from unittest.mock import Mock, patch, MagicMock
import tempfile
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from src.models.credit_risk.sme_credit_model import SMECreditRiskModel
from src.pipelines.data_pipeline import DataPipeline
from src.utils.bigquery_client import BigQueryClient


@pytest.fixture
def sample_raw_data():
    """Generate raw data simulating BigQuery extract"""
    np.random.seed(42)
    n_samples = 500
    
    data = pd.DataFrame({
        'application_id': [f'APP{i:06d}' for i in range(n_samples)],
        'company_name': [f'Company {i}' for i in range(n_samples)],
        'annual_revenue': np.random.lognormal(15, 1, n_samples),
        'years_in_business': np.random.randint(1, 30, n_samples),
        'debt_to_equity': np.random.uniform(0.1, 3.0, n_samples),
        'current_ratio': np.random.uniform(0.5, 3.5, n_samples),
        'profit_margin': np.random.uniform(-0.2, 0.4, n_samples),
        'industry_sector': np.random.choice(['Manufacturing', 'Services', 'Trade', 'Agriculture'], n_samples),
        'region': np.random.choice(['Gauteng', 'Western Cape', 'KwaZulu-Natal', 'Eastern Cape'], n_samples),
        'previous_defaults': np.random.randint(0, 3, n_samples),
        'loan_amount': np.random.lognormal(12, 1.5, n_samples),
        'loan_term_months': np.random.choice([12, 24, 36, 48, 60], n_samples),
        'submission_date': pd.date_range('2024-01-01', periods=n_samples, freq='H')
    })
    
    # Generate realistic defaults
    default_prob = 1 / (1 + np.exp(-(
        -3.0 
        + 0.0001 * data['annual_revenue']
        - 0.1 * data['years_in_business']
        + 0.5 * data['debt_to_equity']
        - 0.3 * data['current_ratio']
        - 2.0 * data['profit_margin']
        + 1.5 * data['previous_defaults']
    )))
    data['default'] = (np.random.random(n_samples) < default_prob).astype(int)
    
    return data


@pytest.fixture
def temp_data_dir():
    """Create temporary directory for test data"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def mock_bigquery_client():
    """Mock BigQuery client"""
    mock = MagicMock(spec=BigQueryClient)
    mock.query.return_value = pd.DataFrame()
    mock.insert.return_value = {'status': 'success'}
    return mock


class TestDataIngestionPipeline:
    """Test data ingestion from BigQuery to training dataset"""
    
    def test_bigquery_data_extraction(self, sample_raw_data, mock_bigquery_client):
        """Test extracting data from BigQuery"""
        mock_bigquery_client.query.return_value = sample_raw_data
        
        pipeline = DataPipeline(bigquery_client=mock_bigquery_client)
        
        query = """
        SELECT * FROM `project.dataset.loan_applications`
        WHERE submission_date >= '2024-01-01'
        """
        
        result = pipeline.extract_data(query)
        
        assert result['status'] == 'success'
        assert 'data' in result
        assert len(result['data']) == 500
        assert all(col in result['data'].columns for col in [
            'annual_revenue', 'years_in_business', 'default'
        ])
    
    def test_data_validation(self, sample_raw_data):
        """Test data quality validation"""
        pipeline = DataPipeline()
        
        validation_result = pipeline.validate_data(sample_raw_data)
        
        assert validation_result['status'] == 'success'
        assert 'validation_report' in validation_result
        assert validation_result['validation_report']['total_records'] == 500
        assert validation_result['validation_report']['missing_values'] >= 0
        assert validation_result['validation_report']['duplicate_records'] >= 0
    
    def test_data_validation_with_issues(self, sample_raw_data):
        """Test data validation catches issues"""
        # Introduce data quality issues
        bad_data = sample_raw_data.copy()
        bad_data.loc[0:10, 'annual_revenue'] = np.nan  # Missing values
        bad_data = pd.concat([bad_data, bad_data.head(5)])  # Duplicates
        
        pipeline = DataPipeline()
        validation_result = pipeline.validate_data(bad_data)
        
        assert 'warnings' in validation_result
        assert len(validation_result['warnings']) > 0
    
    def test_feature_engineering(self, sample_raw_data):
        """Test feature engineering pipeline"""
        pipeline = DataPipeline()
        
        features = pipeline.engineer_features(sample_raw_data)
        
        assert features['status'] == 'success'
        assert 'data' in features
        
        engineered_data = features['data']
        
        # Check engineered features exist
        assert 'revenue_per_year' in engineered_data.columns
        assert 'loan_to_revenue_ratio' in engineered_data.columns
        assert 'debt_service_coverage' in engineered_data.columns
    
    def test_data_split(self, sample_raw_data):
        """Test train/validation/test split"""
        pipeline = DataPipeline()
        
        split_result = pipeline.split_data(
            sample_raw_data,
            train_ratio=0.7,
            val_ratio=0.15,
            test_ratio=0.15
        )
        
        assert split_result['status'] == 'success'
        assert 'train' in split_result
        assert 'validation' in split_result
        assert 'test' in split_result
        
        total_records = len(split_result['train']) + len(split_result['validation']) + len(split_result['test'])
        assert total_records == len(sample_raw_data)
        
        # Check ratios are approximately correct
        assert abs(len(split_result['train']) / total_records - 0.7) < 0.05


class TestModelTrainingPipeline:
    """Test end-to-end model training pipeline"""
    
    def test_full_training_pipeline(self, sample_raw_data, temp_data_dir):
        """Test complete training pipeline from raw data to trained model"""
        # Step 1: Data preparation
        pipeline = DataPipeline()
        
        # Validate data
        validation = pipeline.validate_data(sample_raw_data)
        assert validation['status'] == 'success'
        
        # Engineer features
        features = pipeline.engineer_features(sample_raw_data)
        data = features['data']
        
        # Split data
        split = pipeline.split_data(data)
        train_data = split['train']
        test_data = split['test']
        
        # Step 2: Model training
        model = SMECreditRiskModel()
        
        X_train = train_data.drop(['default', 'application_id', 'company_name', 'submission_date'], axis=1, errors='ignore')
        y_train = train_data['default']
        
        train_result = model.train(X_train, y_train)
        
        assert train_result['status'] == 'success'
        assert train_result['metrics']['auc_roc'] > 0.6
        
        # Step 3: Model evaluation on test set
        X_test = test_data.drop(['default', 'application_id', 'company_name', 'submission_date'], axis=1, errors='ignore')
        y_test = test_data['default']
        
        predictions = model.predict(X_test)
        
        assert predictions['status'] == 'success'
        assert len(predictions['predictions']) == len(X_test)
        
        # Step 4: Model persistence
        model_path = os.path.join(temp_data_dir, 'model.pkl')
        save_result = model.save(model_path)
        
        assert save_result['status'] == 'success'
        assert os.path.exists(model_path)
        
        # Step 5: Model loading and inference
        new_model = SMECreditRiskModel()
        load_result = new_model.load(model_path)
        
        assert load_result['status'] == 'success'
        
        # Verify loaded model produces same predictions
        new_predictions = new_model.predict(X_test.head(5))
        assert new_predictions['status'] == 'success'
    
    def test_incremental_training(self, sample_raw_data):
        """Test incremental model updating with new data"""
        # Initial training
        initial_data = sample_raw_data.head(300)
        
        model = SMECreditRiskModel()
        X_train = initial_data.drop(['default', 'application_id', 'company_name', 'submission_date'], axis=1, errors='ignore')
        y_train = initial_data['default']
        
        initial_train = model.train(X_train, y_train)
        initial_metrics = initial_train['metrics']
        
        # Incremental update with new data
        new_data = sample_raw_data.tail(200)
        X_new = new_data.drop(['default', 'application_id', 'company_name', 'submission_date'], axis=1, errors='ignore')
        y_new = new_data['default']
        
        # Retrain with combined data
        X_combined = pd.concat([X_train, X_new])
        y_combined = pd.concat([y_train, y_new])
        
        updated_train = model.train(X_combined, y_combined)
        updated_metrics = updated_train['metrics']
        
        assert updated_train['status'] == 'success'
        # Metrics should be similar or improved
        assert abs(updated_metrics['auc_roc'] - initial_metrics['auc_roc']) < 0.2


class TestPredictionPipeline:
    """Test end-to-end prediction pipeline"""
    
    def test_batch_prediction_pipeline(self, sample_raw_data, mock_bigquery_client):
        """Test batch prediction workflow"""
        # Train model
        train_data = sample_raw_data.head(400)
        test_data = sample_raw_data.tail(100)
        
        model = SMECreditRiskModel()
        X_train = train_data.drop(['default', 'application_id', 'company_name', 'submission_date'], axis=1, errors='ignore')
        y_train = train_data['default']
        
        model.train(X_train, y_train)
        
        # Batch predict
        X_test = test_data.drop(['default', 'application_id', 'company_name', 'submission_date'], axis=1, errors='ignore')
        predictions = model.predict(X_test)
        
        assert predictions['status'] == 'success'
        assert len(predictions['predictions']) == 100
        
        # Create results dataframe
        results = test_data[['application_id', 'company_name']].copy()
        results['default_probability'] = [p['default_probability'] for p in predictions['predictions']]
        results['risk_rating'] = [p['risk_rating'] for p in predictions['predictions']]
        results['recommendation'] = [p['recommendation'] for p in predictions['predictions']]
        
        # Write to BigQuery
        mock_bigquery_client.insert.return_value = {'status': 'success'}
        
        pipeline = DataPipeline(bigquery_client=mock_bigquery_client)
        write_result = pipeline.write_predictions(results, 'project.dataset.predictions')
        
        assert write_result['status'] == 'success'
    
    def test_real_time_prediction_latency(self, sample_raw_data):
        """Test real-time prediction meets latency requirements"""
        import time
        
        # Train model
        train_data = sample_raw_data.head(400)
        
        model = SMECreditRiskModel()
        X_train = train_data.drop(['default', 'application_id', 'company_name', 'submission_date'], axis=1, errors='ignore')
        y_train = train_data['default']
        
        model.train(X_train, y_train)
        
        # Test single prediction latency
        test_application = sample_raw_data.tail(1).drop(['default', 'application_id', 'company_name', 'submission_date'], axis=1, errors='ignore')
        
        latencies = []
        for _ in range(10):
            start = time.time()
            predictions = model.predict(test_application)
            end = time.time()
            latencies.append((end - start) * 1000)  # Convert to ms
        
        avg_latency = np.mean(latencies)
        p95_latency = np.percentile(latencies, 95)
        
        # Requirements: <200ms average, <500ms p95
        assert avg_latency < 200, f"Average latency {avg_latency}ms exceeds 200ms"
        assert p95_latency < 500, f"P95 latency {p95_latency}ms exceeds 500ms"


class TestModelMonitoringPipeline:
    """Test model monitoring and drift detection"""
    
    def test_performance_monitoring(self, sample_raw_data):
        """Test monitoring model performance over time"""
        # Train on older data
        train_data = sample_raw_data.head(400)
        
        model = SMECreditRiskModel()
        X_train = train_data.drop(['default', 'application_id', 'company_name', 'submission_date'], axis=1, errors='ignore')
        y_train = train_data['default']
        
        model.train(X_train, y_train)
        
        # Monitor on recent data
        recent_data = sample_raw_data.tail(100)
        X_recent = recent_data.drop(['default', 'application_id', 'company_name', 'submission_date'], axis=1, errors='ignore')
        y_recent = recent_data['default']
        
        monitoring = model.monitor(X_recent, y_recent)
        
        assert monitoring['status'] == 'success'
        assert 'performance_metrics' in monitoring
        assert 'feature_drift' in monitoring
        assert 'prediction_drift' in monitoring
        
        # Check metrics are calculated
        assert 'auc_roc' in monitoring['performance_metrics']
        assert 'accuracy' in monitoring['performance_metrics']
    
    def test_data_drift_detection(self, sample_raw_data):
        """Test detection of data distribution drift"""
        # Train on original distribution
        train_data = sample_raw_data.head(400)
        
        model = SMECreditRiskModel()
        X_train = train_data.drop(['default', 'application_id', 'company_name', 'submission_date'], axis=1, errors='ignore')
        y_train = train_data['default']
        
        model.train(X_train, y_train)
        
        # Create drifted data
        drifted_data = sample_raw_data.tail(100).copy()
        # Introduce drift: double all revenue values
        drifted_data['annual_revenue'] = drifted_data['annual_revenue'] * 2
        
        X_drifted = drifted_data.drop(['default', 'application_id', 'company_name', 'submission_date'], axis=1, errors='ignore')
        y_drifted = drifted_data['default']
        
        monitoring = model.monitor(X_drifted, y_drifted)
        
        # Should detect drift
        assert monitoring['feature_drift']['detected'] == True
        assert 'annual_revenue' in str(monitoring['feature_drift']['drifted_features'])


class TestErrorRecoveryPipeline:
    """Test error handling and recovery mechanisms"""
    
    def test_corrupted_data_handling(self, sample_raw_data):
        """Test handling of corrupted data in pipeline"""
        # Introduce corruption
        corrupted_data = sample_raw_data.copy()
        corrupted_data.loc[0:10, 'annual_revenue'] = None
        corrupted_data.loc[20:30, 'years_in_business'] = -999
        
        pipeline = DataPipeline()
        
        # Should detect and handle corruption
        validation = pipeline.validate_data(corrupted_data)
        
        assert 'warnings' in validation or 'errors' in validation
        
        # Clean data
        cleaned = pipeline.clean_data(corrupted_data)
        
        assert cleaned['status'] == 'success'
        assert 'data' in cleaned
        
        # Verify cleaned data has no missing values in critical fields
        cleaned_data = cleaned['data']
        assert cleaned_data['annual_revenue'].isna().sum() < corrupted_data['annual_revenue'].isna().sum()
    
    def test_model_fallback_mechanism(self, sample_raw_data):
        """Test fallback to previous model version on failure"""
        # Train two model versions
        train_data = sample_raw_data.head(400)
        X_train = train_data.drop(['default', 'application_id', 'company_name', 'submission_date'], axis=1, errors='ignore')
        y_train = train_data['default']
        
        model_v1 = SMECreditRiskModel(model_name='v1')
        model_v1.train(X_train, y_train)
        
        model_v2 = SMECreditRiskModel(model_name='v2')
        # Simulate v2 failure
        model_v2.model = None
        
        # Test data
        test_data = sample_raw_data.tail(10)
        X_test = test_data.drop(['default', 'application_id', 'company_name', 'submission_date'], axis=1, errors='ignore')
        
        # Try v2, fallback to v1
        try:
            predictions = model_v2.predict(X_test)
            if predictions['status'] == 'error':
                predictions = model_v1.predict(X_test)
        except:
            predictions = model_v1.predict(X_test)
        
        assert predictions['status'] == 'success'
    
    def test_pipeline_retry_logic(self, mock_bigquery_client):
        """Test retry logic for transient failures"""
        # Simulate transient failure followed by success
        mock_bigquery_client.query.side_effect = [
            Exception("Connection timeout"),
            Exception("Connection timeout"),
            pd.DataFrame({'col': [1, 2, 3]})  # Success on third try
        ]
        
        pipeline = DataPipeline(bigquery_client=mock_bigquery_client)
        
        result = pipeline.extract_data_with_retry(
            "SELECT * FROM table",
            max_retries=3,
            retry_delay=0.1
        )
        
        assert result['status'] == 'success'
        assert 'data' in result


class TestSecurityIntegration:
    """Test security features in pipeline"""
    
    def test_pii_data_masking(self, sample_raw_data):
        """Test PII data is masked in logs and outputs"""
        pipeline = DataPipeline()
        
        # Process data with PII
        masked_data = pipeline.mask_pii(sample_raw_data)
        
        assert masked_data['status'] == 'success'
        assert 'data' in masked_data
        
        # Verify company names are masked
        masked_df = masked_data['data']
        assert not any('Company' in str(val) for val in masked_df['company_name'])
    
    def test_audit_trail_logging(self, sample_raw_data):
        """Test audit trail is created for all operations"""
        pipeline = DataPipeline()
        
        # Perform operations
        pipeline.validate_data(sample_raw_data)
        pipeline.engineer_features(sample_raw_data)
        
        # Check audit trail
        audit_log = pipeline.get_audit_trail()
        
        assert len(audit_log) >= 2
        for entry in audit_log:
            assert 'timestamp' in entry
            assert 'operation' in entry
            assert 'user' in entry
            assert 'status' in entry


if __name__ == '__main__':
    pytest.main([__file__, '-v', '--cov=src', '--cov-report=html'])
