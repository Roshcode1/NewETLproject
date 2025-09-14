import argparse
import os
import sys

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(project_root)

from src.etl import ETLProcessor
from src.utils import load_config, setup_logging

def main():
    # Set up argument parser
    parser = argparse.ArgumentParser(description="Run the ETL pipeline.")
    parser.add_argument(
        '--source',
        type=str,
        choices=['csv', 'mysql'],
        default='csv',
        help="Specify the data source: 'csv' or 'mysql'. Default is 'csv'."
    )
    parser.add_argument(
        '--config',
        type=str,
        default='config/config.yml',
        help="Path to the configuration file. Default is 'config/config.yml'."
    )
    args = parser.parse_args()

    # Load configuration
    config = load_config(args.config)

    # Setup logging
    setup_logging(config['paths']['log_file'])

    # Initialize and run the ETL processor
    etl_processor = ETLProcessor(config)
    etl_processor.run_pipeline(source_type=args.source)

if __name__ == "__main__":
    main()
