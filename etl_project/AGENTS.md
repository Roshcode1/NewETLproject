# ETL Project Agent Instructions

This document provides instructions for setting up and running the ETL project.

## Setup

1.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

2.  **Configure the environment:**
    -   Copy `config/config.yml.template` to `config/config.yml`.
    -   Update `config/config.yml` with your database credentials, email settings, and file paths.

## Running the ETL Pipeline

To run the ETL pipeline, use the `main.py` script. You can specify the data source (`csv` or `mysql`) using the `--source` flag.

### From CSV

```bash
python src/main.py --source csv
```

### From MySQL

Before running from MySQL, ensure that you have a source table in your database.

```bash
python src/main.py --source mysql
```

## Running Tests

To run the unit tests, use the following command from the project root directory:

```bash
python -m unittest discover tests
```
