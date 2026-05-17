# Speak2Query

A natural language to SQL query converter that allows users to query their data using plain English.

## Features

- User authentication and file management
- Natural language to SQL conversion
- CSV file upload and automatic table creation
- Query history tracking
- User profile management
- Session management
- Password reset functionality

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set up the database:
```bash
mysql -u root -p < setup_database.sql
```

3. Create required directories:
```bash
mkdir -p uploads/profile_pictures
```

4. Run the application:
```bash
python app3.py
```

The application will be available at `http://localhost:5000`

## Usage

1. Register a new account or login with the test account:
   - Username: test
   - Password: 123

2. Upload a CSV file through the dashboard

3. Select the uploaded file from the dropdown

4. Enter your query in natural language, for example:
   - "Show me all records"
   - "Find records where age is greater than 30"
   - "List the top 5 records by salary"
   - "Show me records where name contains 'John'"

5. View the generated SQL query and results

## Project Structure

- `app3.py` - Main application file
- `custom_sql_model.py` - Custom SQL model for natural language processing
- `models.py` - Database models
- `templates/` - HTML templates
- `uploads/` - Directory for uploaded files
- `requirements.txt` - Python dependencies
- `setup_database.sql` - Database setup script

## Security Features

- Password hashing
- SQL injection prevention
- Session management
- File upload validation
- CSRF protection

## Contributing

Feel free to submit issues and enhancement requests! 