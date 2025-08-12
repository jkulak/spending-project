"""CLI command for CSV import with comprehensive logging."""

import argparse
import sys
from pathlib import Path

import structlog

from importers import CSVImporter

logger = structlog.get_logger(__name__)


def main():
    """Main CLI entry point for CSV import."""
    parser = argparse.ArgumentParser(
        description='Import CSV expense data into the spendings database',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m cli.import_command data.csv
  python -m cli.import_command --no-auto-categories data.csv
  python -m cli.import_command --progress 50 large_file.csv

The CSV file should have the format exported from expense tracking apps
with columns: Date&Time, Account, Category, Payee/Place, Amount, Cleared, Note
        """
    )
    
    parser.add_argument(
        'file_path',
        help='Path to the CSV file to import'
    )
    
    parser.add_argument(
        '--no-auto-categories',
        action='store_true',
        help='Do not automatically create missing categories'
    )
    
    parser.add_argument(
        '--progress',
        type=int,
        default=100,
        help='Progress reporting interval (default: 100 rows)'
    )
    
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Parse and validate data without importing to database'
    )
    
    args = parser.parse_args()
    
    # Validate file exists
    file_path = Path(args.file_path)
    if not file_path.exists():
        logger.error("file_not_found", file_path=str(file_path))
        print(f"Error: File not found: {file_path}")
        sys.exit(1)
    
    if not file_path.is_file():
        logger.error("path_not_file", file_path=str(file_path))
        print(f"Error: Path is not a file: {file_path}")
        sys.exit(1)
    
    # Configure importer
    auto_create_categories = not args.no_auto_categories
    
    logger.info(
        "import_command_started",
        file_path=str(file_path),
        auto_create_categories=auto_create_categories,
        progress_interval=args.progress,
        dry_run=args.dry_run
    )
    
    print(f"Starting import of: {file_path}")
    print(f"Auto-create categories: {auto_create_categories}")
    print(f"Progress interval: {args.progress} rows")
    
    if args.dry_run:
        print("DRY RUN MODE - No data will be imported")
        logger.warning("dry_run_mode_enabled")
    
    try:
        # Create and run importer
        importer = CSVImporter(
            auto_create_categories=auto_create_categories,
            progress_interval=args.progress
        )
        
        if args.dry_run:
            # For dry run, we could implement a validation-only mode
            print("\\nDry run mode not yet implemented - would validate file structure and data")
            logger.info("dry_run_completed", file_path=str(file_path))
            return 0
        
        # Run actual import
        result = importer.import_file(str(file_path))
        
        # Print results
        print("\\n" + "="*60)
        print("IMPORT SUMMARY")
        print("="*60)
        
        summary = result['summary']
        print(f"File: {file_path}")
        print(f"Total rows processed: {summary['total_processed']}")
        print(f"Successfully imported: {summary['successful']}")
        print(f"Failed: {summary['failed']}")
        print(f"Warnings: {summary['warnings']}")
        print(f"Categories created: {summary['categories_created']}")
        
        if summary['duration_seconds']:
            print(f"Duration: {summary['duration_seconds']} seconds")
        
        if result['success']:
            print("\\n✅ Import completed successfully!")
            logger.info("import_command_completed_successfully", **summary)
        else:
            print("\\n❌ Import completed with errors:")
            for error in result['errors'][:10]:  # Show first 10 errors
                print(f"  • {error}")
            
            if len(result['errors']) > 10:
                print(f"  ... and {len(result['errors']) - 10} more errors")
            
            logger.error(
                "import_command_completed_with_errors",
                error_count=len(result['errors']),
                **summary
            )
        
        # Print warnings if any
        if summary['warnings'] > 0:
            print(f"\\n⚠️  {summary['warnings']} warnings generated (check logs for details)")
        
        # Exit code based on success
        return 0 if result['success'] else 1
        
    except KeyboardInterrupt:
        logger.warning("import_interrupted_by_user")
        print("\\n\\nImport interrupted by user")
        return 130
    except Exception as e:
        logger.critical(
            "import_command_failed",
            error=str(e),
            error_type=type(e).__name__,
            file_path=str(file_path)
        )
        print(f"\\nUnexpected error: {e}")
        return 1


if __name__ == '__main__':
    sys.exit(main())