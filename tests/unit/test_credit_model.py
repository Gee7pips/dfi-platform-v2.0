"""
Unit tests for SME Credit Risk Model
Tests model training, prediction, and explainability features
"""

import pytest
import numpy as np
import pandas as pd
from unittest.mock import Mock, patch, MagicMock
from src.models.credit_risk.sme_credit_model import SMECreditRiskModel


@pytest.fixture
def sample_data():
    """Generate sample training data"""
    np.random.seed(42)
    n_samples = 1000
    
    data = pd.DataFrame({
        'annual_revenue': np.random.lognormal(15, 1, n_samples),
        'years_in_business': np.random.randint(1, 30, n_samples),
        'debt_to_equity': np.random.uniform(0.1, 3.0, n_samples),
        'current_ratio': np.random.uniform(0.5, 3.5, n_samples),
        'profit_margin': np.random.uniform(-0.2, 0.4, n_samples),
        'industry_sector': np.random.choice(['Manufacturing', 'Services', 'Trade', 'Agriculture'], n_samples),
        'region': np.random.choice(['Gauteng', 'Western Cape', 'KwaZulu-Natal', 'Eastern Cape'], n_samples),
        'previous_defaults': np.random.randint(0, 3, n_samples),
        'loan_amount': np.random.lognormal(12, 1.5, n_samples),
        'loan_term_months': np.random.choice([12, 24, 36, 48, 60], n_samples)
    })
    
    # Generate target with realistic default rate (~8%)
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
def trained_model(sample_data):
    """Train a model for testing"""
    model = SMECreditRiskModel(model_name='test_model')
    
    X = sample_data.drop('default', axis=1)
    y = sample_data['default']
    
    model.train(X, y, test_size=0.2, random_state=42)
    return model


class TestSMECreditRiskModel:
    """Test suite for SME Credit Risk Model"""
    
    def test_model_initialization(self):
        """Test model initialization with default parameters"""
        model = SMECreditRiskModel()
        
        assert model.model_name == 'sme_credit_risk'
        assert model.model is None
        assert model.preprocessor is None
        assert model.feature_names is None
        assert model.metrics == {}
        assert model.training_date is None
    
    def test_model_initialization_custom(self):
        """Test model initialization with custom parameters"""
        model = SMECreditRiskModel(
            model_name='custom_model',
            max_depth=5,
            n_estimators=50,
            learning_rate=0.05
        )
        
        assert model.model_name == 'custom_model'
        assert model.model_params['max_depth'] == 5
        assert model.model_params['n_estimators'] == 50
        assert model.model_params['learning_rate'] == 0.05
    
    def test_train_model_success(self, sample_data):
        """Test successful model training"""
        model = SMECreditRiskModel()
        
        X = sample_data.drop('default', axis=1)
        y = sample_data['default']
        
        result = model.train(X, y, test_size=0.2, random_state=42)
        
        assert result['status'] == 'success'
        assert 'metrics' in result
        assert 'auc_roc' in result['metrics']
        assert 'accuracy' in result['metrics']
        assert 'precision' in result['metrics']
        assert 'recall' in result['metrics']
        assert 'f1_score' in result['metrics']
        
        # Check model artifacts are created
        assert model.model is not None
        assert model.preprocessor is not None
        assert model.feature_names is not None
        assert model.training_date is not None
        
        # Check reasonable performance
        assert result['metrics']['auc_roc'] > 0.6
        assert result['metrics']['accuracy'] > 0.5
    
    def test_train_model_insufficient_data(self):
        """Test training with insufficient data"""
        model = SMECreditRiskModel()
        
        # Create tiny dataset
        X = pd.DataFrame({
            'feature1': [1, 2, 3],
            'feature2': [4, 5, 6]
        })
        y = pd.Series([0, 1, 0])
        
        result = model.train(X, y)
        
        assert result['status'] == 'error'
        assert 'insufficient data' in result['message'].lower()
    
    def test_train_model_imbalanced_classes(self, sample_data):
        """Test training with highly imbalanced classes"""
        model = SMECreditRiskModel()
        
        # Create imbalanced dataset (1% defaults)
        X = sample_data.drop('default', axis=1).head(100)
        y = pd.Series([0]*99 + [1])
        
        result = model.train(X, y)
        
        # Should handle imbalanced data gracefully
        assert result['status'] == 'success'
        assert 'class_imbalance_warning' in result
    
    def test_predict_single(self, trained_model, sample_data):
        """Test prediction on single application"""
        application = sample_data.drop('default', axis=1).iloc[0:1]
        
        result = trained_model.predict(application)
        
        assert result['status'] == 'success'
        assert 'predictions' in result
        assert len(result['predictions']) == 1
        
        pred = result['predictions'][0]
        assert 'default_probability' in pred
        assert 'risk_rating' in pred
        assert 'recommendation' in pred
        assert 0 <= pred['default_probability'] <= 1
        assert pred['risk_rating'] in ['Low', 'Medium', 'High', 'Very High']
    
    def test_predict_batch(self, trained_model, sample_data):
        """Test batch prediction"""
        applications = sample_data.drop('default', axis=1).head(10)
        
        result = trained_model.predict(applications)
        
        assert result['status'] == 'success'
        assert len(result['predictions']) == 10
        
        for pred in result['predictions']:
            assert 0 <= pred['default_probability'] <= 1
            assert pred['risk_rating'] in ['Low', 'Medium', 'High', 'Very High']
    
    def test_predict_untrained_model(self, sample_data):
        """Test prediction with untrained model"""
        model = SMECreditRiskModel()
        application = sample_data.drop('default', axis=1).iloc[0:1]
        
        result = model.predict(application)
        
        assert result['status'] == 'error'
        assert 'not trained' in result['message'].lower()
    
    def test_predict_missing_features(self, trained_model):
        """Test prediction with missing required features"""
        incomplete_data = pd.DataFrame({
            'annual_revenue': [1000000],
            'years_in_business': [5]
            # Missing other required features
        })
        
        result = trained_model.predict(incomplete_data)
        
        assert result['status'] == 'error'
        assert 'missing features' in result['message'].lower()
    
    def test_explain_single(self, trained_model, sample_data):
        """Test SHAP explanation for single prediction"""
        application = sample_data.drop('default', axis=1).iloc[0:1]
        
        result = trained_model.explain(application)
        
        assert result['status'] == 'success'
        assert 'explanations' in result
        assert len(result['explanations']) == 1
        
        explanation = result['explanations'][0]
        assert 'top_factors' in explanation
        assert 'shap_values' in explanation
        assert len(explanation['top_factors']) <= 5
        
        for factor in explanation['top_factors']:
            assert 'feature' in factor
            assert 'value' in factor
            assert 'impact' in factor
            assert factor['impact'] in ['increases', 'decreases']
    
    def test_explain_batch(self, trained_model, sample_data):
        """Test SHAP explanation for batch predictions"""
        applications = sample_data.drop('default', axis=1).head(5)
        
        result = trained_model.explain(applications)
        
        assert result['status'] == 'success'
        assert len(result['explanations']) == 5
    
    def test_risk_rating_thresholds(self, trained_model):
        """Test risk rating assignment based on probability thresholds"""
        # Create test data with known probabilities
        test_cases = [
            {'prob': 0.02, 'expected': 'Low'},
            {'prob': 0.08, 'expected': 'Medium'},
            {'prob': 0.18, 'expected': 'High'},
            {'prob': 0.35, 'expected': 'Very High'}
        ]
        
        for case in test_cases:
            rating = trained_model._get_risk_rating(case['prob'])
            assert rating == case['expected'], f"Probability {case['prob']} should map to {case['expected']}"
    
    def test_model_save_load(self, trained_model, tmp_path):
        """Test model serialization and deserialization"""
        save_path = str(tmp_path / "test_model.pkl")
        
        # Save model
        save_result = trained_model.save(save_path)
        assert save_result['status'] == 'success'
        assert save_result['path'] == save_path
        
        # Load model
        new_model = SMECreditRiskModel()
        load_result = new_model.load(save_path)
        
        assert load_result['status'] == 'success'
        assert new_model.model is not None
        assert new_model.preprocessor is not None
        assert new_model.feature_names == trained_model.feature_names
        assert new_model.metrics == trained_model.metrics
    
    def test_model_metadata(self, trained_model):
        """Test model metadata retrieval"""
        metadata = trained_model.get_metadata()
        
        assert 'model_name' in metadata
        assert 'model_type' in metadata
        assert 'version' in metadata
        assert 'training_date' in metadata
        assert 'performance_metrics' in metadata
        assert 'feature_names' in metadata
        assert 'model_params' in metadata
    
    def test_feature_importance(self, trained_model):
        """Test feature importance extraction"""
        importance = trained_model.get_feature_importance()
        
        assert importance['status'] == 'success'
        assert 'feature_importance' in importance
        assert len(importance['feature_importance']) > 0
        
        # Check top features are returned
        top_features = importance['feature_importance'][:5]
        for feature_info in top_features:
            assert 'feature' in feature_info
            assert 'importance' in feature_info
            assert feature_info['importance'] >= 0
    
    def test_categorical_encoding(self, sample_data):
        """Test categorical variable encoding"""
        model = SMECreditRiskModel()
        
        X = sample_data.drop('default', axis=1)
        y = sample_data['default']
        
        model.train(X, y)
        
        # Verify categorical columns are encoded
        assert model.preprocessor is not None
        
        # Test prediction with different categories
        test_data = pd.DataFrame({
            'annual_revenue': [2000000],
            'years_in_business': [10],
            'debt_to_equity': [1.5],
            'current_ratio': [2.0],
            'profit_margin': [0.15],
            'industry_sector': ['Technology'],  # New category
            'region': ['Gauteng'],
            'previous_defaults': [0],
            'loan_amount': [500000],
            'loan_term_months': [36]
        })
        
        result = model.predict(test_data)
        assert result['status'] == 'success'
    
    def test_cross_validation(self, sample_data):
        """Test model cross-validation"""
        model = SMECreditRiskModel()
        
        X = sample_data.drop('default', axis=1)
        y = sample_data['default']
        
        cv_result = model.cross_validate(X, y, cv_folds=3)
        
        assert cv_result['status'] == 'success'
        assert 'cv_scores' in cv_result
        assert 'mean_score' in cv_result
        assert 'std_score' in cv_result
        assert len(cv_result['cv_scores']) == 3
        assert 0 <= cv_result['mean_score'] <= 1
    
    def test_hyperparameter_tuning(self, sample_data):
        """Test hyperparameter optimization"""
        model = SMECreditRiskModel()
        
        X = sample_data.drop('default', axis=1)
        y = sample_data['default']
        
        param_grid = {
            'max_depth': [3, 5],
            'n_estimators': [50, 100],
            'learning_rate': [0.05, 0.1]
        }
        
        tune_result = model.tune_hyperparameters(X, y, param_grid, cv=3)
        
        assert tune_result['status'] == 'success'
        assert 'best_params' in tune_result
        assert 'best_score' in tune_result
        assert model.model_params == tune_result['best_params']
    
    def test_model_monitoring_metrics(self, trained_model, sample_data):
        """Test model monitoring and drift detection"""
        X_new = sample_data.drop('default', axis=1).tail(100)
        y_new = sample_data['default'].tail(100)
        
        monitoring = trained_model.monitor(X_new, y_new)
        
        assert monitoring['status'] == 'success'
        assert 'performance_metrics' in monitoring
        assert 'feature_drift' in monitoring
        assert 'prediction_drift' in monitoring
        
        # Check for drift warnings
        if monitoring['feature_drift']['detected']:
            assert 'drifted_features' in monitoring['feature_drift']
    
    @pytest.mark.parametrize("missing_rate", [0.1, 0.3, 0.5])
    def test_missing_data_handling(self, sample_data, missing_rate):
        """Test model handles missing data appropriately"""
        model = SMECreditRiskModel()
        
        # Introduce missing values
        X = sample_data.drop('default', axis=1).copy()
        y = sample_data['default']
        
        mask = np.random.random(X.shape) < missing_rate
        X_missing = X.copy()
        for col in X_missing.columns:
            if X_missing[col].dtype in ['float64', 'int64']:
                X_missing.loc[mask[:, list(X.columns).index(col)], col] = np.nan
        
        result = model.train(X_missing, y)
        
        # Should handle missing data with imputation
        assert result['status'] == 'success'
        assert 'missing_data_imputed' in result


class TestModelIntegration:
    """Integration tests for end-to-end workflows"""
    
    def test_full_training_prediction_cycle(self, sample_data):
        """Test complete workflow from training to prediction"""
        model = SMECreditRiskModel(model_name='integration_test')
        
        # Split data
        train_data = sample_data.head(800)
        test_data = sample_data.tail(200)
        
        X_train = train_data.drop('default', axis=1)
        y_train = train_data['default']
        X_test = test_data.drop('default', axis=1)
        
        # Train
        train_result = model.train(X_train, y_train)
        assert train_result['status'] == 'success'
        
        # Predict
        pred_result = model.predict(X_test)
        assert pred_result['status'] == 'success'
        assert len(pred_result['predictions']) == 200
        
        # Explain
        explain_result = model.explain(X_test.head(5))
        assert explain_result['status'] == 'success'
        assert len(explain_result['explanations']) == 5
    
    def test_model_versioning(self, sample_data, tmp_path):
        """Test model versioning and rollback"""
        X = sample_data.drop('default', axis=1)
        y = sample_data['default']
        
        # Train v1
        model_v1 = SMECreditRiskModel(model_name='test_v1')
        model_v1.train(X, y)
        v1_metrics = model_v1.metrics.copy()
        
        path_v1 = str(tmp_path / "model_v1.pkl")
        model_v1.save(path_v1)
        
        # Train v2 with different params
        model_v2 = SMECreditRiskModel(model_name='test_v2', max_depth=10)
        model_v2.train(X, y)
        
        # Load v1 and compare
        model_loaded = SMECreditRiskModel()
        model_loaded.load(path_v1)
        
        assert model_loaded.model_name == 'test_v1'
        assert model_loaded.metrics == v1_metrics
    
    def test_concurrent_predictions(self, trained_model, sample_data):
        """Test thread-safety for concurrent predictions"""
        import concurrent.futures
        
        applications = sample_data.drop('default', axis=1).head(100)
        
        def predict_subset(start, end):
            return trained_model.predict(applications.iloc[start:end])
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            futures = [
                executor.submit(predict_subset, i, i+25) 
                for i in range(0, 100, 25)
            ]
            
            results = [f.result() for f in futures]
        
        # All predictions should succeed
        for result in results:
            assert result['status'] == 'success'
            assert len(result['predictions']) == 25


if __name__ == '__main__':
    pytest.main([__file__, '-v', '--cov=src/models/credit_risk', '--cov-report=html'])
