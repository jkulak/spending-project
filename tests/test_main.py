import os
import sys
from unittest.mock import patch

# Add the src directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from main import main


@patch("main.initialize_database")
@patch("main.check_connection")
@patch("main.logger")
def test_main_with_successful_database_connection(mock_logger, mock_check, mock_init):
    """Test main function with successful database connection and initialization."""
    mock_check.return_value = True
    mock_init.return_value = True
    
    main()
    
    mock_check.assert_called_once()
    mock_init.assert_called_once()
    
    # Check that appropriate log messages were called
    log_calls = [str(call) for call in mock_logger.info.call_args_list]
    assert any("Starting spendings application" in call for call in log_calls)
    assert any("Database connection successful" in call for call in log_calls)
    assert any("Database initialized successfully" in call for call in log_calls)


@patch("main.initialize_database")
@patch("main.check_connection")
@patch("main.logger")
def test_main_with_database_connection_failure(mock_logger, mock_check, mock_init):
    """Test main function with database connection failure."""
    mock_check.return_value = False
    
    main()
    
    mock_check.assert_called_once()
    mock_init.assert_not_called()
    
    # Check that warning was logged
    mock_logger.warning.assert_called_once_with("Database connection failed - continuing without database")


@patch("main.initialize_database")
@patch("main.check_connection") 
@patch("main.logger")
def test_main_with_database_initialization_failure(mock_logger, mock_check, mock_init):
    """Test main function with database initialization failure."""
    mock_check.return_value = True
    mock_init.return_value = False
    
    main()
    
    mock_check.assert_called_once()
    mock_init.assert_called_once()
    
    # Check that warning was logged
    mock_logger.warning.assert_called_once_with("Database initialization failed")
