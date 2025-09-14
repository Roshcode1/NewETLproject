import pandas as pd
from sqlalchemy import create_engine
import time
import os
import logging
from tqdm import tqdm
import smtplib
from email.mime.text import MIMEText
import plotly.express as px
import shutil
from datetime import datetime

class ETLProcessor:
    def __init__(self, config):
        self.config = config
        self.db_engine = None
        self.connection_retries = 3

    def _create_db_engine(self):
        """Creates a database engine with retry logic."""
        attempt = 0
        while attempt < self.connection_retries:
            try:
                db_config = self.config['db']
                engine = create_engine(
                    f"mysql+mysqlconnector://{db_config['user']}:{db_config['password']}@{db_config['host']}:{db_config['port']}/{db_config['database']}"
                )
                # Test connection
                connection = engine.connect()
                connection.close()
                logging.info("Database connection successful.")
                self.db_engine = engine
                return
            except Exception as e:
                attempt += 1
                logging.warning(f"Database connection failed. Attempt {attempt}/{self.connection_retries}. Retrying in 5 seconds...")
                time.sleep(5)
        logging.error("Could not establish database connection after multiple retries.")
        raise Exception("Database connection failed.")

    def extract(self, source_type='csv'):
        """Extracts data from a given source (CSV or MySQL)."""
        logging.info(f"Extracting data from {source_type}...")
        if source_type == 'csv':
            input_path = self.config['paths']['input_csv']
            self.archive_raw_data(input_path)
            with tqdm(total=1, desc="Extracting from CSV") as pbar:
                df = pd.read_csv(input_path)
                pbar.update(1)
            return df
        elif source_type == 'mysql':
            if not self.db_engine:
                self._create_db_engine()
            table_name = self.config['db'].get('source_table', 'raw_sales') # Example table
            with tqdm(total=1, desc=f"Extracting from MySQL table {table_name}") as pbar:
                df = pd.read_sql(f"SELECT * FROM {table_name}", self.db_engine)
                pbar.update(1)
            return df
        else:
            raise ValueError("Unsupported source type. Use 'csv' or 'mysql'.")

    def transform(self, df):
        """Transforms the data."""
        logging.info("Transforming data...")
        with tqdm(total=4, desc="Transforming data") as pbar:
            df['Amount'] = df['Amount'].fillna(df['Amount'].median())
            pbar.update(1)
            df['Product'] = df['Product'].fillna('Unknown')
            pbar.update(1)
            df.columns = [col.lower() for col in df.columns]
            pbar.update(1)
            df.drop_duplicates(inplace=True)
            pbar.update(1)
        logging.info("Data transformation complete.")
        return df

    def load(self, df, table_name='clean_sales_data'):
        """Loads the transformed data into MySQL and saves to CSV."""
        if not self.db_engine:
            self._create_db_engine()

        logging.info(f"Loading data into MySQL table: {table_name}...")
        with tqdm(total=1, desc=f"Loading to MySQL") as pbar:
            df.to_sql(table_name, self.db_engine, if_exists='replace', index=False)
            pbar.update(1)
        logging.info("Data loaded to MySQL successfully.")

        output_path = self.config['paths']['output_csv']
        timestamp = datetime.now().strftime('%Y-%m-%d')
        versioned_output_path = output_path.replace('.csv', f'_{timestamp}.csv')
        logging.info(f"Saving data to CSV: {versioned_output_path}")
        df.to_csv(versioned_output_path, index=False)
        logging.info("Data saved to CSV successfully.")

    def generate_data_quality_report(self, df):
        """Generates a data quality report."""
        logging.info("Generating data quality report...")
        report_path = self.config['reports']['data_quality_report']
        with open(report_path, 'w') as f:
            f.write("Data Quality Report\n")
            f.write("="*20 + "\n\n")
            f.write(f"Report generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write("1. Shape of the dataset:\n")
            f.write(f"Rows: {df.shape[0]}, Columns: {df.shape[1]}\n\n")
            f.write("2. Null values per column:\n")
            f.write(str(df.isnull().sum()) + "\n\n")
            f.write("3. Duplicate rows:\n")
            f.write(f"Number of duplicate rows: {df.duplicated().sum()}\n\n")
            f.write("4. Column statistics:\n")
            f.write(str(df.describe(include='all')) + "\n\n")
        logging.info(f"Data quality report saved to {report_path}")

    def archive_raw_data(self, filepath):
        """Archives the raw data file."""
        archive_dir = self.config['paths']['archive']
        if not os.path.exists(archive_dir):
            os.makedirs(archive_dir)

        filename = os.path.basename(filepath)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        archive_path = os.path.join(archive_dir, f"{timestamp}_{filename}")

        logging.info(f"Archiving raw data from {filepath} to {archive_path}")
        shutil.copy(filepath, archive_path)

    def send_notification(self, subject, body):
        """Sends an email notification."""
        logging.info("Sending email notification...")
        email_config = self.config['email']
        msg = MIMEText(body)
        msg['Subject'] = subject
        msg['From'] = email_config['sender_email']
        msg['To'] = email_config['receiver_email']

        try:
            with smtplib.SMTP(email_config['smtp_server'], email_config['smtp_port']) as server:
                server.starttls()
                server.login(email_config['sender_email'], email_config['password'])
                server.send_message(msg)
            logging.info("Email notification sent successfully.")
        except Exception as e:
            logging.error(f"Failed to send email notification: {e}")

    def generate_dashboard(self, df):
        """Generates an interactive dashboard using Plotly."""
        logging.info("Generating dashboard preview...")
        top_products = df.groupby('product')['amount'].sum().nlargest(10).reset_index()
        fig = px.bar(top_products, x='product', y='amount', title='Top 10 Products by Sales')
        dashboard_path = 'output/dashboard.html'
        fig.write_html(dashboard_path)
        logging.info(f"Dashboard saved to {dashboard_path}")

    def run_pipeline(self, source_type='csv'):
        """Runs the full ETL pipeline."""
        try:
            logging.info("ETL pipeline started.")
            data = self.extract(source_type=source_type)
            self.generate_data_quality_report(data.copy())
            transformed_data = self.transform(data.copy())
            self.load(transformed_data)
            self.generate_dashboard(transformed_data)
            logging.info("ETL pipeline finished successfully.")
            self.send_notification("ETL Run Successful", "The ETL process completed without errors.")
        except Exception as e:
            logging.error(f"ETL pipeline failed: {e}")
            self.send_notification("ETL Run Failed", f"The ETL process failed with the following error:\n{e}")
