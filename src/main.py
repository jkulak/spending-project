import os

from dotenv import load_dotenv

from utils.logger_config import logger
from database import check_connection, initialize_database


def hello():
    """Print a greeting message from environment variable."""
    logger.info("Loading environment configuration")
    load_dotenv()
    greeting = os.getenv("GREETING_MESSAGE", "Hello, World!")

    if greeting == "Hello, World!":
        logger.info("Using default greeting message", greeting_message=greeting)
    else:
        logger.info(
            "Environment variable loaded successfully", greeting_message=greeting
        )

    print(greeting)


def main():
    """Main application entry point."""
    logger.info("Starting spendings application")
    
    # Check database connection
    logger.info("Checking database connection")
    if check_connection():
        logger.info("Database connection successful")
        
        # Initialize database if needed
        if initialize_database():
            logger.info("Database initialized successfully")
        else:
            logger.warning("Database initialization failed")
    else:
        logger.warning("Database connection failed - continuing without database")
    
    # Run the hello function
    hello()
    
    logger.info("Application completed")


if __name__ == "__main__":
    main()
