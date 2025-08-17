from database import check_connection, initialize_database
from utils.logger_config import logger


def main():
    """Main application entry point."""
    logger.info("Starting spendings application")

    # Check database readiness
    logger.info("Checking database connection")
    if check_connection():
        logger.info("Database connection successful")

        # Verify database readiness (schema should be managed by Alembic)
        if initialize_database():
            logger.info("Database ready for application")
        else:
            logger.warning("Database readiness check failed")
    else:
        logger.warning("Database connection failed - continuing without database")

    logger.info("Application completed")


if __name__ == "__main__":
    main()
