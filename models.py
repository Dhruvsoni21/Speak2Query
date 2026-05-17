from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
import re
import uuid

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(100))
    bio = db.Column(db.Text)
    profile_picture = db.Column(db.String(255))
    theme = db.Column(db.String(20), default='light')
    language = db.Column(db.String(10), default='en')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    # Relationships
    files = db.relationship('UserFile', backref='user', lazy=True)
    sessions = db.relationship('UserSession', backref='user', lazy=True)
    password_resets = db.relationship('PasswordReset', backref='user', lazy=True)
    
    def set_password(self, password):
        self.password = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password, password)
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'full_name': self.full_name,
            'bio': self.bio,
            'profile_picture': self.profile_picture,
            'theme': self.theme,
            'language': self.language,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None
        }

class UserFile(db.Model):
    __tablename__ = 'user_files'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(255), nullable=False)
    table_name = db.Column(db.String(100), nullable=False)
    file_size = db.Column(db.Integer, nullable=False)
    row_count = db.Column(db.Integer, nullable=False)
    column_count = db.Column(db.Integer, nullable=False)
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'filename': self.filename,
            'original_filename': self.original_filename,
            'table_name': self.table_name,
            'upload_date': self.upload_date.isoformat(),
            'file_size': self.file_size,
            'row_count': self.row_count,
            'column_count': self.column_count
        }

class UserSession(db.Model):
    __tablename__ = 'user_sessions'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    session_id = db.Column(db.String(36), unique=True, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def is_expired(self):
        return datetime.utcnow() > self.expires_at

class PasswordReset(db.Model):
    __tablename__ = 'password_resets'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    token = db.Column(db.String(36), unique=True, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    used = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def is_expired(self):
        return datetime.utcnow() > self.expires_at

class Query(db.Model):
    __tablename__ = 'queries'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), nullable=False)
    query = db.Column(db.Text, nullable=False)
    sql_query = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

class QueryModel:
    def __init__(self, table_name, columns):
        self.table_name = table_name
        self.columns = columns
        self.column_types = self._infer_column_types()
        
    def _infer_column_types(self):
        """Infer the data type of each column based on its name."""
        type_mappings = {
            'name': ['name', 'firstname', 'first_name', 'first', 'lastname', 'last_name', 'last', 'full_name', 'fullname'],
            'first_name': ['firstname', 'first_name', 'first', 'name'],
            'last_name': ['lastname', 'last_name', 'last', 'surname', 'family_name'],
            'email': ['email', 'email_address', 'mail', 'e_mail'],
            'date': ['date', 'created_at', 'created', 'birth_date', 'birthday', 'dob', 'start_date', 'end_date'],
            'price': ['price', 'cost', 'amount', 'value', 'fee'],
            'quantity': ['quantity', 'qty', 'count', 'number', 'amount'],
            'description': ['description', 'desc', 'details', 'info', 'information', 'about'],
            'category': ['category', 'categories', 'type', 'group', 'section'],
            'status': ['status', 'state', 'condition'],
            'id': ['id', 'identifier', 'key', 'code']
        }
        
        column_types = {}
        for col in self.columns:
            col_lower = col.lower()
            for type_name, patterns in type_mappings.items():
                if any(pattern in col_lower for pattern in patterns):
                    column_types[col] = type_name
                    break
            if col not in column_types:
                column_types[col] = 'text'  # Default type
        return column_types
    
    def find_column_by_type(self, type_hint):
        """Find a column that matches the given type hint."""
        for col, col_type in self.column_types.items():
            if col_type == type_hint:
                return col
        return None
    
    def build_select_clause(self, select_text):
        """Build the SELECT clause of the SQL query."""
        select_text = select_text.strip().lower()
        
        if select_text in ['*', 'all', 'everything']:
            return '*'
        
        # Handle multiple column selection
        if ',' in select_text:
            columns = [col.strip() for col in select_text.split(',')]
            return ', '.join([f"`{col}`" for col in columns if col in self.columns])
        
        # Handle single column
        if select_text in self.columns:
            return f"`{select_text}`"
        
        # Try to find matching column
        for col in self.columns:
            if col.lower() == select_text:
                return f"`{col}`"
        
        return '*'
    
    def build_where_clause(self, conditions):
        """Build the WHERE clause of the SQL query."""
        if not conditions:
            return ''
        
        where_parts = []
        for condition in conditions:
            if isinstance(condition, dict):
                column = condition.get('column')
                operator = condition.get('operator', '=')
                value = condition.get('value')
                
                if column in self.columns:
                    if operator.upper() in ['LIKE', 'NOT LIKE']:
                        where_parts.append(f"`{column}` {operator} '%{value}%'")
                    else:
                        where_parts.append(f"`{column}` {operator} '{value}'")
        
        return ' AND '.join(where_parts) if where_parts else ''
    
    def build_order_clause(self, order_by, direction='ASC'):
        """Build the ORDER BY clause of the SQL query."""
        if not order_by or order_by not in self.columns:
            return ''
        
        direction = direction.upper() if direction.upper() in ['ASC', 'DESC'] else 'ASC'
        return f"ORDER BY `{order_by}` {direction}"
    
    def build_limit_clause(self, limit):
        """Build the LIMIT clause of the SQL query."""
        if not limit or not isinstance(limit, int) or limit <= 0:
            return ''
        return f"LIMIT {limit}"
    
    def parse_query(self, query_text):
        """Parse natural language query and convert to SQL."""
        query_text = query_text.lower().strip()
        
        # Initialize query parts
        select_clause = '*'
        where_conditions = []
        order_clause = ''
        limit_clause = ''
        
        # Parse SELECT clause
        if 'show' in query_text or 'get' in query_text or 'select' in query_text:
            select_part = query_text.split('where')[0].split('from')[0].replace('show', '').replace('get', '').replace('select', '').strip()
            select_clause = self.build_select_clause(select_part)
        
        # Parse WHERE conditions
        if 'where' in query_text:
            where_part = query_text.split('where')[1].split('order by')[0].split('limit')[0].strip()
            conditions = self._parse_where_conditions(where_part)
            where_conditions.extend(conditions)
        
        # Parse ORDER BY
        if 'order by' in query_text:
            order_part = query_text.split('order by')[1].split('limit')[0].strip()
            order_clause = self._parse_order_by(order_part)
        
        # Parse LIMIT
        if 'limit' in query_text:
            limit_part = query_text.split('limit')[1].strip()
            limit_clause = self._parse_limit(limit_part)
        
        # Build the final SQL query
        sql_parts = [f"SELECT {select_clause} FROM {self.table_name}"]
        
        where_clause = self.build_where_clause(where_conditions)
        if where_clause:
            sql_parts.append(f"WHERE {where_clause}")
        
        if order_clause:
            sql_parts.append(order_clause)
        
        if limit_clause:
            sql_parts.append(limit_clause)
        
        return ' '.join(sql_parts)
    
    def _parse_where_conditions(self, where_text):
        """Parse WHERE conditions from natural language."""
        conditions = []
        
        # Split conditions by AND/OR
        parts = re.split(r'\s+(?:and|or)\s+', where_text)
        
        for part in parts:
            # Handle comparison operators
            for operator in ['=', '>', '<', '>=', '<=', '!=']:
                if operator in part:
                    col, val = part.split(operator)
                    col = col.strip()
                    val = val.strip().strip("'").strip('"')
                    if col in self.columns:
                        conditions.append({
                            'column': col,
                            'operator': operator,
                            'value': val
                        })
            
            # Handle LIKE conditions
            if 'like' in part or 'contains' in part:
                col = part.split('like')[0].split('contains')[0].strip()
                val = part.split('like')[1].split('contains')[1].strip().strip("'").strip('"')
                if col in self.columns:
                    conditions.append({
                        'column': col,
                        'operator': 'LIKE',
                        'value': val
                    })
        
        return conditions
    
    def _parse_order_by(self, order_text):
        """Parse ORDER BY clause from natural language."""
        if 'desc' in order_text.lower():
            direction = 'DESC'
            order_text = order_text.lower().replace('desc', '').strip()
        else:
            direction = 'ASC'
            order_text = order_text.lower().replace('asc', '').strip()
        
        if order_text in self.columns:
            return f"ORDER BY `{order_text}` {direction}"
        return ''
    
    def _parse_limit(self, limit_text):
        """Parse LIMIT clause from natural language."""
        try:
            limit = int(limit_text)
            return f"LIMIT {limit}"
        except ValueError:
            return '' 