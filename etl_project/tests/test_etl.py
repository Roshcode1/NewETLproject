import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
import os
import sys

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(project_root)

from src.etl import ETLProcessor
from src.utils import load_config

class TestETLProcessor(unittest.TestCase):

    def setUp(self):
        """Set up for tests."""
        # Load config and create a sample DataFrame
        self.config = load_config('config/config.yml')
        self.sample_df = pd.DataFrame({
            'orderid': [1, 2],
            'product': ['Laptop', 'Mouse'],
            'amount': [1200, 25]
        })
        # Ensure output and archive directories exist and are clean
        os.makedirs('output', exist_ok=True)
        archive_dir = self.config['paths']['archive']
        if os.path.exists(archive_dir):
            for f in os.listdir(archive_dir):
                os.remove(os.path.join(archive_dir, f))
        else:
            os.makedirs(archive_dir)


    @patch('src.etl.create_engine')
    def test_load_to_mysql_and_versioned_csv(self, mock_create_engine):
        """Test the loading of data into MySQL and a versioned CSV."""
        # Mock the database engine and the to_sql method
        mock_engine = MagicMock()
        mock_create_engine.return_value = mock_engine

        processor = ETLProcessor(self.config)
        processor.db_engine = mock_engine # Manually set the mocked engine

        # Mock the to_sql method on the DataFrame
        with patch.object(pd.DataFrame, 'to_sql') as mock_to_sql:
            # Run the load function
            processor.load(self.sample_df, table_name='test_table')

            # Assert that to_sql was called correctly
            mock_to_sql.assert_called_once_with(
                'test_table',
                mock_engine,
                if_exists='replace',
                index=False
            )

            # Assert that the versioned CSV is created
            output_path = self.config['paths']['output_csv']
            from datetime import datetime
            timestamp = datetime.now().strftime('%Y-%m-%d')
            versioned_csv_path = output_path.replace('.csv', f'_{timestamp}.csv')

            self.assertTrue(os.path.exists(versioned_csv_path))

            # Check if the filename contains the correct timestamp
            self.assertIn(timestamp, versioned_csv_path)

            # Clean up the created csv file
            os.remove(versioned_csv_path)

    def test_data_quality_report(self):
        """Test the generation of the data quality report."""
        processor = ETLProcessor(self.config)

        # Create a dataframe with known issues
        data = {
            'col1': [1, 2, 3, 2, None],
            'col2': ['A', 'B', 'C', 'B', 'D']
        }
        df = pd.DataFrame(data)

        # Generate the report
        processor.generate_data_quality_report(df)

        # Read the report and assert its contents
        report_path = self.config['reports']['data_quality_report']
        self.assertTrue(os.path.exists(report_path))

        with open(report_path, 'r') as f:
            content = f.read()

        self.assertIn("Rows: 5, Columns: 2", content)
        self.assertIn("col1    1", content) # Null value count
        self.assertIn("Number of duplicate rows: 1", content)

        # Clean up the report file
        os.remove(report_path)

    @patch('src.etl.smtplib.SMTP')
    def test_send_notification(self, mock_smtp):
        """Test the email notification functionality."""
        # Mock the SMTP server
        mock_server = MagicMock()
        mock_smtp.return_value.__enter__.return_value = mock_server

        processor = ETLProcessor(self.config)

        # Call the send_notification method
        subject = "Test Subject"
        body = "Test Body"
        processor.send_notification(subject, body)

        # Assert that the SMTP server was called correctly
        email_config = self.config['email']
        mock_smtp.assert_called_once_with(email_config['smtp_server'], email_config['smtp_port'])

        # Assert that the server methods were called
        mock_server.starttls.assert_called_once()
        mock_server.login.assert_called_once_with(email_config['sender_email'], email_config['password'])
        mock_server.send_message.assert_called_once()

        # Check the content of the sent message
        sent_msg = mock_server.send_message.call_args[0][0]
        self.assertEqual(sent_msg['Subject'], subject)
        self.assertEqual(sent_msg.get_payload(), body)

    @patch('src.etl.create_engine')
    def test_db_connection_retry(self, mock_create_engine):
        """Test the retry logic for database connection."""
        # Configure the mock to raise an exception twice, then succeed
        mock_create_engine.side_effect = [
            Exception("Connection failed"),
            Exception("Connection failed"),
            MagicMock()
        ]

        processor = ETLProcessor(self.config)
        processor.connection_retries = 3

        # This should succeed after retrying
        processor._create_db_engine()

        # Assert that create_engine was called 3 times
        self.assertEqual(mock_create_engine.call_count, 3)

        # Now test a case where it fails all retries
        mock_create_engine.side_effect = Exception("Connection failed")
        processor.connection_retries = 2

        with self.assertRaises(Exception) as context:
            processor._create_db_engine()

        self.assertEqual(mock_create_engine.call_count, 5) # 3 from before + 2 now
        self.assertTrue('Database connection failed' in str(context.exception))

    @patch('src.etl.px.bar')
    def test_generate_dashboard(self, mock_px_bar):
        """Test the generation of the dashboard."""
        # Mock the figure object that px.bar returns
        mock_fig = MagicMock()
        mock_px_bar.return_value = mock_fig

        processor = ETLProcessor(self.config)

        # Create a sample dataframe
        data = {'product': ['A', 'B', 'A'], 'amount': [10, 20, 30]}
        df = pd.DataFrame(data)

        # Generate the dashboard
        processor.generate_dashboard(df)

        # Assert that plotly express bar was called
        mock_px_bar.assert_called_once()

        # Assert that write_html was called with the correct path
        dashboard_path = 'output/dashboard.html'
        mock_fig.write_html.assert_called_once_with(dashboard_path)

    def test_archive_raw_data(self):
        """Test the auto-archiving of raw data."""
        # Create a temporary file for the test
        test_raw_data_path = 'data/test_raw_data.csv'
        with open(test_raw_data_path, 'w') as f:
            f.write("test data")

        processor = ETLProcessor(self.config)
        processor.archive_raw_data(test_raw_data_path)

        # Check that the archived file exists
        archive_dir = self.config['paths']['archive']
        archived_files = [f for f in os.listdir(archive_dir) if f.endswith('_test_raw_data.csv')]
        self.assertEqual(len(archived_files), 1)

        # Check filename format (timestamp_filename)
        self.assertTrue(archived_files[0].endswith('_' + os.path.basename(test_raw_data_path)))

        # Clean up
        os.remove(test_raw_data_path)
        os.remove(os.path.join(archive_dir, archived_files[0]))

if __name__ == '__main__':
    unittest.main()
