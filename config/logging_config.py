"""Logging configuration for Smart Budget and Expense Advisor."""

import logging
import structlog
from pathlib import Path

# Define log directory
LOG_DIR = Path(__file__).parent.parent / "logs"
LOG_DIR.mkdir(exist_ok=True)

# Log file paths
MAIN_LOG_FILE = LOG_DIR / "smart_budget_advisor.log"
AGENT_LOG_FILE = LOG_DIR / "agent_activities.log"
ERROR_LOG_FILE = LOG_DIR / "errors.log"


def configure_logging(verbose: bool = False):
    """
    Configure structured logging for the application.
    
    Args:
        verbose: If True, set log level to DEBUG, otherwise INFO
    """
    log_level = logging.DEBUG if verbose else logging.INFO
    
    # Configure standard logging
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler(MAIN_LOG_FILE),
            logging.StreamHandler()
        ]
    )
    
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer()
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
    
    return structlog.get_logger()


def get_logger(name: str):
    """Get a logger instance with the specified name."""
    return structlog.get_logger(name)


def setup_logging(level: int = logging.INFO):
    """
    Set up logging with the specified level.
    
    Args:
        level: Logging level (e.g., logging.INFO, logging.DEBUG)
    """
    verbose = level == logging.DEBUG
    configure_logging(verbose=verbose)
