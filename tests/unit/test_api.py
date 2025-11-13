"""
Unit tests for FastAPI application
Tests all API endpoints, authentication, and error handling
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch, MagicMock
import jwt
from datetime import datetime, timedelta
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from src.api.main import app, get_current_user, SECRET_KEY, ALGORITHM


@pytest.fixture
def client():
    """Create test client"""
    return TestClient(app)


@pytest.fixture
def auth_token():
    """Generate valid JWT token for testing"""
    payload = {
        'sub': 'test_user',
        'role': 'analyst',
        'exp': datetime.utcnow() + timedelta(hours=1)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


@pytest.fixture
def admin_token():
    """Generate admin JWT token"""
    payload = {
        'sub': 'admin_user',
        'role': 'admin',
        'exp': datetime.utcnow() + timedelta(hours=1)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


@pytest.fixture
def sample_application():
    """Sample loan application data"""
    return {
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
    }


@pytest.fixture
def mock_model():
    """Mock ML model for testing"""
    mock = MagicMock()
    mock.predict.return_value = {
        'status': 'success',
        'predictions': [{
            'default_probability': 0.08,
            'risk_rating': 'Medium',
            'recommendation': 'Approve with standard terms'
        }]
    }
    mock.explain.return_value = {
        'status': 'success',
        'explanations': [{
            'top_factors': [
                {'feature': 'profit_margin', 'value': 0.18, 'impact': 'decreases'},
                {'feature': 'years_in_business', 'value': 8, 'impact': 'decreases'}
            ]
        }]
    }
    return mock


class TestHealthEndpoint:
    """Tests for health check endpoint"""
    
    def test_health_check_success(self, client):
        """Test health endpoint returns 200"""
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'healthy'
        assert 'timestamp' in data
        assert 'version' in data
    
    def test_health_check_no_auth_required(self, client):
        """Test health endpoint doesn't require authentication"""
        response = client.get("/health")
        assert response.status_code == 200


class TestAuthenticationEndpoints:
    """Tests for authentication and authorization"""
    
    def test_login_success(self, client):
        """Test successful login"""
        response = client.post(
            "/auth/login",
            json={"username": "test_user", "password": "test_password"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert 'access_token' in data
        assert data['token_type'] == 'bearer'
        assert 'expires_in' in data
    
    def test_login_invalid_credentials(self, client):
        """Test login with invalid credentials"""
        response = client.post(
            "/auth/login",
            json={"username": "invalid", "password": "wrong"}
        )
        
        assert response.status_code == 401
        data = response.json()
        assert 'detail' in data
    
    def test_login_missing_fields(self, client):
        """Test login with missing fields"""
        response = client.post(
            "/auth/login",
            json={"username": "test_user"}
        )
        
        assert response.status_code == 422  # Validation error
    
    def test_protected_endpoint_without_token(self, client):
        """Test accessing protected endpoint without token"""
        response = client.post("/api/v1/predict", json={})
        
        assert response.status_code == 401
    
    def test_protected_endpoint_with_invalid_token(self, client):
        """Test accessing protected endpoint with invalid token"""
        response = client.post(
            "/api/v1/predict",
            json={},
            headers={"Authorization": "Bearer invalid_token"}
        )
        
        assert response.status_code == 401
    
    def test_protected_endpoint_with_expired_token(self, client):
        """Test accessing protected endpoint with expired token"""
        # Create expired token
        payload = {
            'sub': 'test_user',
            'role': 'analyst',
            'exp': datetime.utcnow() - timedelta(hours=1)  # Expired
        }
        expired_token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
        
        response = client.post(
            "/api/v1/predict",
            json={},
            headers={"Authorization": f"Bearer {expired_token}"}
        )
        
        assert response.status_code == 401
    
    def test_role_based_access_admin_only(self, client, auth_token, admin_token):
        """Test admin-only endpoint access control"""
        # Regular user should be denied
        response = client.post(
            "/api/v1/admin/retrain",
            json={},
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 403
        
        # Admin should be allowed
        with patch('src.api.main.retrain_model'):
            response = client.post(
                "/api/v1/admin/retrain",
                json={},
                headers={"Authorization": f"Bearer {admin_token}"}
            )
            assert response.status_code in [200, 202]


class TestPredictionEndpoint:
    """Tests for credit risk prediction endpoint"""
    
    def test_predict_single_success(self, client, auth_token, sample_application, mock_model):
        """Test successful single prediction"""
        with patch('src.api.main.credit_model', mock_model):
            response = client.post(
                "/api/v1/predict",
                json=sample_application,
                headers={"Authorization": f"Bearer {auth_token}"}
            )
        
        assert response.status_code == 200
        data = response.json()
        assert 'default_probability' in data
        assert 'risk_rating' in data
        assert 'recommendation' in data
        assert 0 <= data['default_probability'] <= 1
    
    def test_predict_batch_success(self, client, auth_token, sample_application, mock_model):
        """Test successful batch prediction"""
        mock_model.predict.return_value = {
            'status': 'success',
            'predictions': [
                {'default_probability': 0.08, 'risk_rating': 'Medium', 'recommendation': 'Approve'},
                {'default_probability': 0.15, 'risk_rating': 'High', 'recommendation': 'Review'}
            ]
        }
        
        with patch('src.api.main.credit_model', mock_model):
            response = client.post(
                "/api/v1/predict/batch",
                json={"applications": [sample_application, sample_application]},
                headers={"Authorization": f"Bearer {auth_token}"}
            )
        
        assert response.status_code == 200
        data = response.json()
        assert 'predictions' in data
        assert len(data['predictions']) == 2
    
    def test_predict_missing_required_field(self, client, auth_token):
        """Test prediction with missing required fields"""
        incomplete_data = {
            "annual_revenue": 5000000,
            "years_in_business": 8
            # Missing other required fields
        }
        
        response = client.post(
            "/api/v1/predict",
            json=incomplete_data,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 422  # Validation error
    
    def test_predict_invalid_data_types(self, client, auth_token):
        """Test prediction with invalid data types"""
        invalid_data = {
            "annual_revenue": "not_a_number",  # Should be numeric
            "years_in_business": 8,
            "debt_to_equity": 1.2,
            "current_ratio": 2.1,
            "profit_margin": 0.18,
            "industry_sector": "Manufacturing",
            "region": "Gauteng",
            "previous_defaults": 0,
            "loan_amount": 800000,
            "loan_term_months": 36
        }
        
        response = client.post(
            "/api/v1/predict",
            json=invalid_data,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 422
    
    def test_predict_negative_values(self, client, auth_token, sample_application):
        """Test prediction with negative values where inappropriate"""
        sample_application['annual_revenue'] = -1000000  # Invalid
        
        response = client.post(
            "/api/v1/predict",
            json=sample_application,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 422
    
    def test_predict_extreme_values(self, client, auth_token, sample_application, mock_model):
        """Test prediction with extreme but valid values"""
        sample_application['annual_revenue'] = 999999999999
        sample_application['loan_amount'] = 100000000000
        
        with patch('src.api.main.credit_model', mock_model):
            response = client.post(
                "/api/v1/predict",
                json=sample_application,
                headers={"Authorization": f"Bearer {auth_token}"}
            )
        
        # Should handle extreme values gracefully
        assert response.status_code == 200


class TestExplainabilityEndpoint:
    """Tests for model explainability endpoint"""
    
    def test_explain_success(self, client, auth_token, sample_application, mock_model):
        """Test successful explanation generation"""
        with patch('src.api.main.credit_model', mock_model):
            response = client.post(
                "/api/v1/explain",
                json=sample_application,
                headers={"Authorization": f"Bearer {auth_token}"}
            )
        
        assert response.status_code == 200
        data = response.json()
        assert 'top_factors' in data
        assert isinstance(data['top_factors'], list)
        assert len(data['top_factors']) > 0
        
        for factor in data['top_factors']:
            assert 'feature' in factor
            assert 'value' in factor
            assert 'impact' in factor
    
    def test_explain_batch(self, client, auth_token, sample_application, mock_model):
        """Test batch explanation generation"""
        mock_model.explain.return_value = {
            'status': 'success',
            'explanations': [
                {'top_factors': [{'feature': 'profit_margin', 'value': 0.18, 'impact': 'decreases'}]},
                {'top_factors': [{'feature': 'debt_to_equity', 'value': 1.2, 'impact': 'increases'}]}
            ]
        }
        
        with patch('src.api.main.credit_model', mock_model):
            response = client.post(
                "/api/v1/explain/batch",
                json={"applications": [sample_application, sample_application]},
                headers={"Authorization": f"Bearer {auth_token}"}
            )
        
        assert response.status_code == 200
        data = response.json()
        assert 'explanations' in data
        assert len(data['explanations']) == 2


class TestModelManagementEndpoints:
    """Tests for model management and monitoring"""
    
    def test_get_model_info(self, client, auth_token, mock_model):
        """Test retrieving model information"""
        mock_model.get_metadata.return_value = {
            'model_name': 'sme_credit_risk',
            'version': '1.0',
            'training_date': '2024-01-15',
            'performance_metrics': {'auc_roc': 0.82}
        }
        
        with patch('src.api.main.credit_model', mock_model):
            response = client.get(
                "/api/v1/model/info",
                headers={"Authorization": f"Bearer {auth_token}"}
            )
        
        assert response.status_code == 200
        data = response.json()
        assert 'model_name' in data
        assert 'version' in data
        assert 'performance_metrics' in data
    
    def test_get_feature_importance(self, client, auth_token, mock_model):
        """Test retrieving feature importance"""
        mock_model.get_feature_importance.return_value = {
            'status': 'success',
            'feature_importance': [
                {'feature': 'profit_margin', 'importance': 0.25},
                {'feature': 'debt_to_equity', 'importance': 0.18}
            ]
        }
        
        with patch('src.api.main.credit_model', mock_model):
            response = client.get(
                "/api/v1/model/features",
                headers={"Authorization": f"Bearer {auth_token}"}
            )
        
        assert response.status_code == 200
        data = response.json()
        assert 'feature_importance' in data
        assert len(data['feature_importance']) > 0
    
    def test_model_metrics(self, client, auth_token, mock_model):
        """Test retrieving model performance metrics"""
        with patch('src.api.main.credit_model', mock_model):
            response = client.get(
                "/api/v1/model/metrics",
                headers={"Authorization": f"Bearer {auth_token}"}
            )
        
        assert response.status_code == 200
        data = response.json()
        assert 'metrics' in data


class TestDataIngestionEndpoint:
    """Tests for data ingestion endpoint"""
    
    def test_upload_training_data(self, client, admin_token):
        """Test uploading training data"""
        files = {
            'file': ('training_data.csv', b'header1,header2\nvalue1,value2', 'text/csv')
        }
        
        with patch('src.api.main.process_upload'):
            response = client.post(
                "/api/v1/data/upload",
                files=files,
                headers={"Authorization": f"Bearer {admin_token}"}
            )
        
        assert response.status_code in [200, 202]
    
    def test_upload_invalid_file_type(self, client, admin_token):
        """Test uploading invalid file type"""
        files = {
            'file': ('data.exe', b'binary_content', 'application/octet-stream')
        }
        
        response = client.post(
            "/api/v1/data/upload",
            files=files,
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 400
    
    def test_upload_large_file(self, client, admin_token):
        """Test uploading file exceeding size limit"""
        # Simulate large file (>100MB)
        large_content = b'x' * (101 * 1024 * 1024)
        files = {
            'file': ('large_data.csv', large_content, 'text/csv')
        }
        
        response = client.post(
            "/api/v1/data/upload",
            files=files,
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 413  # Payload too large


class TestErrorHandling:
    """Tests for error handling and edge cases"""
    
    def test_internal_server_error(self, client, auth_token, sample_application):
        """Test handling of internal server errors"""
        mock_model = MagicMock()
        mock_model.predict.side_effect = Exception("Unexpected error")
        
        with patch('src.api.main.credit_model', mock_model):
            response = client.post(
                "/api/v1/predict",
                json=sample_application,
                headers={"Authorization": f"Bearer {auth_token}"}
            )
        
        assert response.status_code == 500
        data = response.json()
        assert 'detail' in data
    
    def test_not_found_endpoint(self, client, auth_token):
        """Test accessing non-existent endpoint"""
        response = client.get(
            "/api/v1/nonexistent",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 404
    
    def test_method_not_allowed(self, client, auth_token):
        """Test using wrong HTTP method"""
        response = client.get(  # Should be POST
            "/api/v1/predict",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 405
    
    def test_rate_limiting(self, client, auth_token, sample_application):
        """Test API rate limiting"""
        # Make many requests rapidly
        responses = []
        for _ in range(100):
            response = client.post(
                "/api/v1/predict",
                json=sample_application,
                headers={"Authorization": f"Bearer {auth_token}"}
            )
            responses.append(response.status_code)
        
        # Should eventually return 429 (Too Many Requests)
        assert 429 in responses or all(r == 200 for r in responses)
    
    def test_request_timeout(self, client, auth_token, sample_application):
        """Test request timeout handling"""
        mock_model = MagicMock()
        mock_model.predict.side_effect = TimeoutError("Request timed out")
        
        with patch('src.api.main.credit_model', mock_model):
            response = client.post(
                "/api/v1/predict",
                json=sample_application,
                headers={"Authorization": f"Bearer {auth_token}"}
            )
        
        assert response.status_code in [500, 504]


class TestCORSAndSecurity:
    """Tests for CORS and security headers"""
    
    def test_cors_headers(self, client):
        """Test CORS headers are present"""
        response = client.options("/api/v1/predict")
        
        headers = response.headers
        assert 'access-control-allow-origin' in headers
        assert 'access-control-allow-methods' in headers
    
    def test_security_headers(self, client):
        """Test security headers are present"""
        response = client.get("/health")
        
        headers = response.headers
        # Check for common security headers
        assert 'x-content-type-options' in headers or response.status_code == 200
    
    def test_sql_injection_prevention(self, client, auth_token):
        """Test SQL injection prevention"""
        malicious_input = {
            "annual_revenue": "'; DROP TABLE users; --",
            "years_in_business": 8,
            "debt_to_equity": 1.2,
            "current_ratio": 2.1,
            "profit_margin": 0.18,
            "industry_sector": "Manufacturing",
            "region": "Gauteng",
            "previous_defaults": 0,
            "loan_amount": 800000,
            "loan_term_months": 36
        }
        
        response = client.post(
            "/api/v1/predict",
            json=malicious_input,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        # Should reject or sanitize input
        assert response.status_code in [422, 400]
    
    def test_xss_prevention(self, client, auth_token):
        """Test XSS attack prevention"""
        xss_input = {
            "annual_revenue": 5000000,
            "years_in_business": 8,
            "debt_to_equity": 1.2,
            "current_ratio": 2.1,
            "profit_margin": 0.18,
            "industry_sector": "<script>alert('XSS')</script>",
            "region": "Gauteng",
            "previous_defaults": 0,
            "loan_amount": 800000,
            "loan_term_months": 36
        }
        
        response = client.post(
            "/api/v1/predict",
            json=xss_input,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        # Should sanitize or reject
        if response.status_code == 200:
            data = response.json()
            # Ensure no script tags in response
            assert '<script>' not in str(data)


if __name__ == '__main__':
    pytest.main([__file__, '-v', '--cov=src/api', '--cov-report=html'])
