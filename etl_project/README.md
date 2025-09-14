# Sales Data ETL Pipeline

## Overview

This project is a robust ETL (Extract, Transform, Load) pipeline designed to process sales data. It can extract data from both CSV files and a MySQL database, perform various data cleaning and transformation operations, and then load the cleaned data into a MySQL database and a CSV file. The pipeline also generates a data quality report, archives the raw data, and sends email notifications about the status of the ETL process. Additionally, it creates an interactive HTML dashboard for visualizing the sales data.

## Features

- **Data Extraction:** Extract data from CSV files or a MySQL database.
- **Data Transformation:**
    - Handles missing values in key columns.
    - Standardizes column names.
    - Removes duplicate records.
- **Data Loading:** Load cleaned data into a MySQL table and a timestamped CSV file.
- **Data Quality Reporting:** Generates a text file with a summary of data quality, including dataset shape, null values, and descriptive statistics.
- **Data Archiving:** Automatically archives raw input files with a timestamp.
- **Email Notifications:** Sends email notifications for successful or failed ETL runs.
- **Interactive Dashboard:** Generates an HTML dashboard to visualize key metrics, such as top products by sales.

## Installation

1.  **Clone the repository:**
    ```bash
    git clone <repository-url>
    cd etl-project
    ```

2.  **Install dependencies:**
    Make sure you have Python 3.6+ installed. Then, install the required packages using pip:
    ```bash
    pip install -r requirements.txt
    ```

3.  **Configure the environment:**
    -   Create a copy of the configuration template:
        ```bash
        cp config/config.yml.template config/config.yml
        ```
    -   Edit `config/config.yml` to provide your specific details for the database, email notifications, and file paths.

## Usage

You can run the ETL pipeline from the root of the `etl_project` directory using the `main.py` script.

### Running from a CSV file

To process data from the sample CSV file specified in your `config.yml`, run:
```bash
python src/main.py --source csv
```

### Running from a MySQL database

To process data from a table in your MySQL database, run:
```bash
python src/main.py --source mysql
```
Make sure the source table name in `config.yml` is set correctly.

## Output

After a successful run, the pipeline will produce the following outputs:

-   **MySQL Table:** A table named `clean_sales_data` (or as configured) in your MySQL database with the cleaned data.
-   **CSV File:** A timestamped CSV file (e.g., `output/clean_data_YYYY-MM-DD.csv`) containing the cleaned data.
-   **Data Quality Report:** A file named `output/data_quality_report.txt` with a summary of the data quality checks.
-   **Archived Data:** A timestamped copy of the raw input data will be placed in the `data/archive/` directory.
-   **Log File:** A log file named `etl.log` will be created in the project root with detailed logs of the pipeline's execution.
-   **Dashboard:** An interactive HTML file named `output/dashboard.html` will be generated.
