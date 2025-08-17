"""CLI command for CSV import."""

import argparse
import sys
from pathlib import Path

from importers import CSVImporter


def main():
    """Main CLI entry point for CSV import."""
    parser = argparse.ArgumentParser(
        description='Import CSV expense data into the spendings database',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m cli.import_command data.csv
  python -m cli.import_command --no-auto-categories data.csv
  python -m cli.import_command --no-auto-tags data.csv
  python -m cli.import_command --no-auto-categories --no-auto-tags data.csv
  python -m cli.import_command --dry-run data.csv

The CSV file should have the format exported from expense tracking apps
with columns: Date&Time, Account, Category, Payee/Place, Amount, Cleared, Note

Tags are automatically extracted from hashtags in the Note field (e.g., #food #social).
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
        '--no-auto-tags',
        action='store_true',
        help='Do not automatically create tags from hashtags in notes'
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
        print(f"Error: File not found: {file_path}")
        sys.exit(1)
    
    if not file_path.is_file():
        print(f"Error: Path is not a file: {file_path}")
        sys.exit(1)
    
    # Configure importer
    auto_create_categories = not args.no_auto_categories
    auto_create_tags = not args.no_auto_tags
    
    print(f"Starting import of: {file_path}")
    print(f"Auto-create categories: {auto_create_categories}")
    print(f"Auto-create tags: {auto_create_tags}")
    
    if args.dry_run:
        print("DRY RUN MODE - No data will be imported")
    
    try:
        # Create and run importer
        importer = CSVImporter(
            auto_create_categories=auto_create_categories,
            auto_create_tags=auto_create_tags
        )
        
        if args.dry_run:
            # For dry run, we could implement a validation-only mode
            print("\\nDry run mode not yet implemented - would validate file structure and data")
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
        print(f"Tags created: {summary['tags_created']}")
        
        if summary['duration_seconds']:
            print(f"Duration: {summary['duration_seconds']} seconds")
        
        if result['success']:
            print("\\n✅ Import completed successfully!")
        else:
            print("\\n❌ Import completed with errors:")
            for error in result['errors'][:10]:  # Show first 10 errors
                print(f"  • {error}")
            
            if len(result['errors']) > 10:
                print(f"  ... and {len(result['errors']) - 10} more errors")
        
        # Print warnings if any
        if summary['warnings'] > 0:
            print(f"\\n⚠️  {summary['warnings']} warnings generated:")
            for warning in result['warnings'][:10]:  # Show first 10 warnings
                print(f"  • {warning}")
            
            if len(result['warnings']) > 10:
                print(f"  ... and {len(result['warnings']) - 10} more warnings")
        
        # Exit code based on success
        return 0 if result['success'] else 1
        
    except KeyboardInterrupt:
        print("\\n\\nImport interrupted by user")
        return 130
    except Exception as e:
        print(f"\\nUnexpected error: {e}")
        return 1


if __name__ == '__main__':
    sys.exit(main())