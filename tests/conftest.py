"""
Pytest configuration and shared fixtures
"""

import pytest
import os
import sys
import pandas as pd
import numpy as np
from unittest.mock import Mock, MagicMock

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))


@pytest.fixture(scope='session')
def project_root():
    """Get project root directory"""
    return os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


@pytest.fixture(scope='session')
def test_data_dir(project_root):
    """Get test data directory"""
    data_dir = os.path.join(project_root, 'tests', 'data')
    os.makedirs(data_dir, exist_ok=True)
    return data_dir


@pytest.fixture
def sample_loan_data():
    """Generate sample loan application data"""
    np.random.seed(42)
    n_samples = 100
    
    return pd.DataFrame({
        'application_id': [f'APP{i:06d}' for i in range(n_samples)],
        'annual_revenue': np.random.lognormal(15, 1, n_samples),
        'years_in_business': np.random.randint(1, 30, n_samples),
        'debt_to_equity': np.random.uniform(0.1, 3.0, n_samples),
        'current_ratio': np.random.uniform(0.5, 3.5, n_samples),
        'profit_margin': np.random.uniform(-0.2, 0.4, n_samples),
        'industry_sector': np.random.choice(['Manufacturing', 'Services', 'Trade', 'Agriculture'], n_samples),
        'region': np.random.choice(['Gauteng', 'Western Cape', 'KwaZulu-Natal'], n_samples),
        'previous_defaults': np.random.randint(0, 3, n_samples),
        'loan_amount': np.random.lognormal(12, 1.5, n_samples),
        'loan_term_months': np.random.choice([12, 24, 36, 48, 60], n_samples)
    })


@pytest.fixture
def mock_gcp_credentials():
    """Mock GCP credentials for testing"""
    os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = '/tmp/fake-credentials.json'
    yield
    if 'GOOGLE_APPLICATION_CREDENTIALS' in os.environ:
        del os.environ['GOOGLE_APPLICATION_CREDENTIALS']


@pytest.fixture
def mock_bigquery_client():
    """Mock BigQuery client"""
    mock = MagicMock()
    mock.query.return_value = pd.DataFrame()
    mock.insert_rows_json.return_value = []
    return mock


@pytest.fixture
def mock_vertex_ai():
    """Mock Vertex AI client"""
    mock = MagicMock()
    mock.predict.return_value = {'predictions': [0.1, 0.2, 0.3]}
    return mock


def pytest_configure(config):
    """Configure pytest"""
    # Set environment variables for testing
    os.environ['ENVIRONMENT'] = 'test'
    os.environ['API_DEBUG'] = 'true'
    os.environ['LOG_LEVEL'] = 'DEBUG'


def pytest_collection_modifyitems(config, items):
    """Modify test collection"""
    for item in items:
        # Add markers based on test location
        if 'integration' in str(item.fspath):
            item.add_marker(pytest.mark.integration)
        elif 'unit' in str(item.fspath):
            item.add_marker(pytest.mark.unit)
        elif 'e2e' in str(item.fspath):
            item.add_marker(pytest.mark.e2e)
        
        # Mark tests requiring GCP
        if 'bigquery' in item.name.lower():
            item.add_marker(pytest.mark.requires_bigquery)
        if 'vertex' in item.name.lower():
            item.add_marker(pytest.mark.requires_vertex)


@pytest.fixture(autouse=True)
def reset_environment():
    """Reset environment after each test"""
    yield
    # Cleanup code here if needed
    pass
