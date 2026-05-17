import re
from datetime import datetime
import pandas as pd
import numpy as np
from collections import defaultdict
import json

class EnhancedSQLModel:
    def __init__(self):
        # Initialize base patterns
        self._initialize_patterns()
        # Initialize training data
        self.training_data = []
        self.query_patterns = {}
        
    def _initialize_patterns(self):
        """Initialize base SQL patterns and components"""
        # Enhanced SQL patterns with semantic variations
        self.sql_patterns = {
            'select': {
                'patterns': r'(show|get|list|find|display|select|retrieve|give|what|tell|fetch|return|provide|output|present|view)',
                'semantic_groups': ['query', 'retrieve', 'display', 'show', 'view']
            },
            'where': {
                'patterns': r'(where|with|having|filter|for|when|if|whose|that|which|condition|matching|meet|satisfy|contains|like)',
                'semantic_groups': ['condition', 'filter', 'constraint', 'criteria', 'match']
            },
            'order': {
                'patterns': r'(order|sort|arrange|rank|ordered|sorted|arranged|ranking|sequence|organize|ascending|descending)',
                'semantic_groups': ['sort', 'arrange', 'order', 'sequence', 'rank']
            },
            'group': {
                'patterns': r'(group|aggregate|summarize|categorize|cluster|combine|consolidate|bucket)',
                'semantic_groups': ['group', 'aggregate', 'category', 'cluster', 'summarize']
            },
            'join': {
                'patterns': r'(join|combine|merge|connect|link|relate|associate|pair|match)',
                'semantic_groups': ['combine', 'connect', 'relate', 'link', 'join']
            }
        }
        
        # Enhanced data type inference patterns
        self.type_patterns = {
            'id': {
                'pattern': r'(^id$|_id$|id_|identifier|...)',
                'sql_type': 'INT'
            },
            'text': {
                'pattern': r'(name|title|description|...)',
                'sql_type': 'VARCHAR(255)'
            },
            'number': {
                'pattern': r'(amount|quantity|count|...)',
                'sql_type': 'DECIMAL(10,2)'
            },
            'date': {
                'pattern': r'(date|time|timestamp|...)',
                'sql_type': 'DATETIME'
            }
        }
        
        # Query understanding components with enhanced patterns
        self.query_components = {
            'aggregation': {
                'count': ['count', 'how many', 'number of', 'total number', 'quantity of', 'sum of', 'tally'],
                'sum': ['sum', 'total of', 'add up', 'total amount', 'total value', 'sum up', 'calculate total'],
                'average': ['average', 'mean', 'avg', 'typical', 'expected', 'normal', 'median'],
                'maximum': ['maximum', 'highest', 'most', 'top', 'largest', 'greatest', 'biggest', 'peak'],
                'minimum': ['minimum', 'lowest', 'least', 'bottom', 'smallest', 'tiniest', 'least']
            },
            'comparison': {
                'equals': ['equals', 'is', 'same as', 'matching', 'identical to', 'equal to', 'exactly'],
                'greater': ['greater than', 'more than', 'above', 'over', 'exceeding', 'beyond', 'higher than'],
                'less': ['less than', 'below', 'under', 'beneath', 'lower than', 'smaller than', 'within'],
                'between': ['between', 'from', 'range', 'within', 'spanning', 'falls between', 'in range'],
                'like': ['like', 'similar to', 'contains', 'includes', 'matches pattern', 'resembles'],
                'in': ['in', 'among', 'within set', 'part of', 'included in', 'belongs to'],
                'not': ['not', 'except', 'excluding', 'other than', 'besides', 'apart from']
            },
            'temporal': {
                'current': ['current', 'now', 'today', 'this', 'present', 'ongoing', 'active'],
                'past': ['previous', 'last', 'past', 'ago', 'before', 'earlier', 'former'],
                'future': ['next', 'upcoming', 'future', 'coming', 'following', 'subsequent'],
                'specific': ['year', 'month', 'week', 'day', 'quarter', 'semester', 'decade'],
                'relative': ['recent', 'latest', 'newest', 'oldest', 'earliest', 'most recent']
            },
            'limit': {
                'top': ['top', 'first', 'leading', 'initial', 'beginning'],
                'bottom': ['bottom', 'last', 'trailing', 'final', 'ending'],
                'specific': ['limit', 'only', 'just', 'exactly', 'precisely']
            }
        }

    def _clean_column_name(self, column):
        """Clean and format column name for SQL."""
        return f"`{column}`"

    def _extract_columns(self, query, columns):
        """Extract column names from the query with enhanced pattern matching."""
        requested_columns = []
        query_lower = query.lower()
        
        # Common column patterns
        column_patterns = {
            'email': ['email', 'email address', 'e-mail', 'mail'],
            'name': ['name', 'full name', 'customer name'],
            'phone': ['phone', 'phone number', 'contact number', 'telephone'],
            'address': ['address', 'location', 'place'],
            'date': ['date', 'time', 'when']
        }
        
        # First check for explicit column mentions
        for col in columns:
            col_lower = col.lower()
            if col_lower in query_lower:
                requested_columns.append(col)
                continue
            
            # Check for semantic matches using patterns
            for category, patterns in column_patterns.items():
                if any(pattern in col_lower for pattern in patterns) and \
                   any(pattern in query_lower for pattern in patterns):
                    requested_columns.append(col)
                    break
        
        # Special handling for common query patterns
        if 'email' in query_lower or 'mail' in query_lower:
            email_cols = [col for col in columns if 'email' in col.lower()]
            if email_cols:
                requested_columns.extend(c for c in email_cols if c not in requested_columns)
        
        # Handle "all" keyword properly
        if 'all' in query_lower and not requested_columns:
            return columns
            
        return requested_columns if requested_columns else columns

    def _extract_conditions(self, query, columns):
        """Extract conditions from the query."""
        conditions = []
        query_lower = query.lower()
        
        # Extract comparison conditions
        for col in columns:
            col_lower = col.lower()
            if col_lower not in query_lower:
                continue
                
            # Check for each comparison type
            for comp_type, comp_patterns in self.query_components['comparison'].items():
                for pattern in comp_patterns:
                    if pattern in query_lower:
                        # Extract value after the comparison pattern
                        value_match = re.search(f"{pattern}\\s+([\\w\\s.]+)(?=\\s|$)", query_lower)
                        if value_match:
                            value = value_match.group(1).strip()
                            conditions.append(self._build_condition(col, comp_type, value))
        
        # Extract temporal conditions
        for temp_type, temp_patterns in self.query_components['temporal'].items():
            for pattern in temp_patterns:
                if pattern in query_lower:
                    date_col = next((col for col in columns if any(date_key in col.lower() for date_key in ['date', 'time', 'created', 'updated'])), None)
                    if date_col:
                        conditions.append(self._build_temporal_condition(date_col, temp_type, pattern))
        
        return conditions

    def _build_condition(self, column, comp_type, value):
        """Build a WHERE condition."""
        column = self._clean_column_name(column)
        
        if comp_type == 'equals':
            return f"{column} = '{value}'"
        elif comp_type == 'greater':
            return f"{column} > '{value}'"
        elif comp_type == 'less':
            return f"{column} < '{value}'"
        elif comp_type == 'between':
            if 'and' in value:
                start, end = value.split('and')
                return f"{column} BETWEEN '{start.strip()}' AND '{end.strip()}'"
        
        return None

    def _build_temporal_condition(self, column, temp_type, pattern):
        """Build a temporal condition with enhanced date handling."""
        column = self._clean_column_name(column)
        
        if temp_type == 'current':
            if pattern == 'today':
                return f"DATE({column}) = CURDATE()"
            elif pattern == 'this week':
                return f"YEARWEEK({column}, 1) = YEARWEEK(CURDATE(), 1)"
            elif pattern == 'this month':
                return f"YEAR({column}) = YEAR(CURDATE()) AND MONTH({column}) = MONTH(CURDATE())"
            elif pattern == 'this year':
                return f"YEAR({column}) = YEAR(CURDATE())"
        elif temp_type == 'past':
            if pattern == 'last week':
                return f"{column} BETWEEN DATE_SUB(CURDATE(), INTERVAL 7 DAY) AND CURDATE()"
            elif pattern == 'last month':
                return f"{column} BETWEEN DATE_SUB(CURDATE(), INTERVAL 1 MONTH) AND CURDATE()"
            elif pattern == 'last year':
                return f"{column} BETWEEN DATE_SUB(CURDATE(), INTERVAL 1 YEAR) AND CURDATE()"
            elif 'days ago' in pattern:
                days = int(re.search(r'(\d+)', pattern).group(1))
                return f"{column} = DATE_SUB(CURDATE(), INTERVAL {days} DAY)"
        elif temp_type == 'future':
            if pattern == 'next week':
                return f"{column} BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 7 DAY)"
            elif pattern == 'next month':
                return f"{column} BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 1 MONTH)"
            elif pattern == 'next year':
                return f"{column} BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 1 YEAR)"
        elif temp_type == 'specific':
            if pattern == 'year':
                return f"YEAR({column}) = YEAR(CURDATE())"
            elif pattern == 'month':
                return f"MONTH({column}) = MONTH(CURDATE())"
            elif pattern == 'week':
                return f"YEARWEEK({column}, 1) = YEARWEEK(CURDATE(), 1)"
            elif pattern == 'day':
                return f"DATE({column}) = CURDATE()"
        
        return None

    def _build_order_clause(self, query, columns):
        """Build the ORDER BY clause based on the query."""
        query_lower = query.lower()
        
        # First check if there's any ordering requested
        order_words = ['order', 'sort', 'arrange', 'rank', 'ordered', 'sorted', 'arranged', 'ranking']
        if not any(word in query_lower for word in order_words):
            return ""
        
        # Determine sort direction
        desc_words = ['desc', 'descending', 'highest', 'most', 'largest', 'greatest',
                     'biggest', 'best', 'top', 'reverse', 'decreasing']
        direction = "DESC" if any(word in query_lower for word in desc_words) else "ASC"
        
        # Look for date columns if "date" is mentioned
        if 'date' in query_lower:
            date_columns = [col for col in columns if 'date' in col.lower()]
            if date_columns:
                return f" ORDER BY {self._clean_column_name(date_columns[0])} {direction}"
        
        # Look for specific column after "by" keyword
        by_match = re.search(r'by\s+(\w+)', query_lower)
        if by_match:
            col_hint = by_match.group(1)
            # Find the closest matching column
            for col in columns:
                if col_hint in col.lower():
                    return f" ORDER BY {self._clean_column_name(col)} {direction}"
        
        # If no specific column found but ordering is requested, use first column
        return f" ORDER BY {self._clean_column_name(columns[0])} {direction}"

    def parse_query(self, table_name, columns, query):
        """Parse natural language query to SQL with enhanced error handling and analysis."""
        try:
            if not table_name or not columns or not query:
                raise ValueError("Missing required parameters: table_name, columns, or query")
                
            query_lower = query.lower().strip()
            
            # Log the input parameters for debugging
            print(f"Parsing query - Table: {table_name}, Query: {query_lower}")
            print(f"Available columns: {', '.join(columns)}")
            
            # Extract columns first
            selected_columns = self._extract_columns(query_lower, columns)
            print(f"Selected columns: {', '.join(selected_columns)}")
            
            # Build SELECT clause
            select_clause = "SELECT "
            if selected_columns:
                select_clause += ", ".join(f"`{col}`" for col in selected_columns)
            else:
                select_clause += "*"
            
            # Build FROM clause
            from_clause = f" FROM `{table_name}`"
            
            # Build WHERE clause if needed
            where_clause = ""
            conditions = self._extract_conditions(query_lower, columns)
            if conditions:
                where_clause = " WHERE " + " AND ".join(conditions)
            
            # Build ORDER BY clause if needed
            order_clause = self._build_order_clause(query_lower, columns)
            
            # Combine all parts
            sql_query = select_clause + from_clause + where_clause + order_clause
            
            # Validate and return
            if self.validate_sql(sql_query):
                print(f"Generated SQL: {sql_query}")
                return sql_query
            
            return None
            
        except Exception as e:
            print(f"Error parsing query: {str(e)}")
            return None
    
    def _adapt_sql_query(self, sql_query, new_table_name):
        """Adapt an existing SQL query for a new table."""
        try:
            # Replace the table name
            table_pattern = r'FROM\s+`?\w+`?'
            new_sql = re.sub(table_pattern, f'FROM {self._clean_column_name(new_table_name)}', sql_query)
            
            # Validate the new query
            if self.validate_sql(new_sql):
                return new_sql
            return None
        except Exception as e:
            print(f"Error adapting SQL query: {str(e)}")
            return None

    def validate_sql(self, sql_query):
        """Validate the generated SQL query."""
        if not sql_query:
            return False
            
        sql_lower = sql_query.lower()
        
        # Basic structure validation
        if not sql_lower.startswith('select'):
            return False
        
        # Enhanced SQL injection pattern detection
        dangerous_patterns = [
            '--', ';', 'union', 'drop', 'delete', 'update', 'insert',
            'exec', 'execute', 'truncate', 'alter', 'create', 'modify',
            '/*', '*/', 'xp_', 'sp_', 'waitfor', 'delay', 'benchmark',
            '@@', '@variable', 'information_schema', 'sysobjects', 'sys.'
        ]
        
        # Check for SQL injection patterns with word boundaries
        for pattern in dangerous_patterns:
            if re.search(r'\b' + re.escape(pattern) + r'\b', sql_lower):
                return False
        
        # Check for balanced quotes and backticks
        if sql_query.count("'") % 2 != 0 or sql_query.count("`") % 2 != 0:
            return False
        
        # Validate clause ordering
        clause_order = ['select', 'from', 'where', 'group by', 'having', 'order by', 'limit']
        last_pos = -1
        for clause in clause_order:
            pos = sql_lower.find(clause)
            if pos != -1 and pos < last_pos:
                return False
            if pos != -1:
                last_pos = pos
        
        # Additional validation for proper spacing around operators
        if re.search(r'[<>!=]=?\s*[\'"`]', sql_query):  # Check for proper operator spacing
            return False
            
        return True 

    def _infer_column_types(self):
        """Infer the data type of each column based on its name and common patterns."""
        type_mappings = {
            'name': {
                'patterns': ['name', 'firstname', 'first_name', 'first', 'lastname', 'last_name', 'last', 'full_name', 'fullname'],
                'sql_type': 'VARCHAR(100)'
            },
            'email': {
                'patterns': ['email', 'email_address', 'mail', 'e_mail'],
                'sql_type': 'VARCHAR(255)'
            },
            'date': {
                'patterns': ['date', 'created_at', 'created', 'birth_date', 'birthday', 'dob', 'start_date', 'end_date', 'subscription', 'joined'],
                'sql_type': 'DATETIME'
            },
            'price': {
                'patterns': ['price', 'cost', 'amount', 'value', 'fee', 'salary', 'revenue', 'income'],
                'sql_type': 'DECIMAL(10,2)'
            },
            'quantity': {
                'patterns': ['quantity', 'qty', 'count', 'number', 'amount', 'stock', 'inventory'],
                'sql_type': 'INT'
            },
            'description': {
                'patterns': ['description', 'desc', 'details', 'info', 'information', 'about', 'bio', 'summary'],
                'sql_type': 'TEXT'
            },
            'phone': {
                'patterns': ['phone', 'telephone', 'mobile', 'contact', 'cell'],
                'sql_type': 'VARCHAR(20)'
            },
            'address': {
                'patterns': ['address', 'street', 'city', 'state', 'country', 'zip', 'postal'],
                'sql_type': 'VARCHAR(255)'
            },
            'url': {
                'patterns': ['url', 'website', 'web', 'link', 'site'],
                'sql_type': 'VARCHAR(255)'
            },
            'boolean': {
                'patterns': ['is_', 'has_', 'can_', 'active', 'enabled', 'status', 'flag'],
                'sql_type': 'BOOLEAN'
            },
            'id': {
                'patterns': ['id', 'identifier', 'key', 'code', '_id', 'uuid'],
                'sql_type': 'INT'
            }
        }
        
        column_types = {}
        for col in self.columns:
            col_lower = col.lower()
            matched = False
            
            # Check each type pattern
            for type_name, type_info in type_mappings.items():
                if any(pattern in col_lower for pattern in type_info['patterns']):
                    column_types[col] = type_info['sql_type']
                    matched = True
                    break
            
            # If no match found, use default type
            if not matched:
                column_types[col] = 'VARCHAR(255)'  # Default type
                
        return column_types 

    def train_on_query(self, natural_query, sql_query, table_name=None, success=True):
        """Train the model on a new query pattern."""
        try:
            # Store the query pattern
            pattern = {
                'natural_query': natural_query.lower().strip(),
                'sql_query': sql_query.strip(),
                'table_name': table_name,
                'success': success,
                'timestamp': datetime.now()
            }
            
            # Extract key patterns from the query
            pattern['components'] = self._extract_query_components(pattern['natural_query'])
            
            # Store in training data
            self.training_data.append(pattern)
            
            # Update query patterns
            self._update_query_patterns(pattern)
            
            print(f"Trained on new query pattern: {pattern['natural_query']}")
            return True
            
        except Exception as e:
            print(f"Error training on query: {str(e)}")
            return False
    
    def _extract_query_components(self, query):
        """Extract key components from a natural language query."""
        components = {
            'select_terms': [],
            'where_terms': [],
            'order_terms': [],
            'group_terms': [],
            'aggregation_terms': []
        }
        
        query_lower = query.lower()
        
        # Extract components based on patterns
        for clause, pattern_info in self.sql_patterns.items():
            matches = re.findall(pattern_info['patterns'], query_lower)
            if matches:
                components[f'{clause}_terms'].extend(matches)
        
        # Extract aggregation terms
        for agg_type, patterns in self.query_components['aggregation'].items():
            if any(pattern in query_lower for pattern in patterns):
                components['aggregation_terms'].append(agg_type)
        
        return components
    
    def _update_query_patterns(self, pattern):
        """Update query patterns based on new training data."""
        components = pattern['components']
        
        # Create a pattern key based on components
        pattern_key = '_'.join([
            '+'.join(components['select_terms']),
            '+'.join(components['where_terms']),
            '+'.join(components['order_terms']),
            '+'.join(components['aggregation_terms'])
        ])
        
        if pattern_key not in self.query_patterns:
            self.query_patterns[pattern_key] = {
                'count': 0,
                'success_rate': 0,
                'examples': []
            }
        
        # Update pattern statistics
        stats = self.query_patterns[pattern_key]
        stats['count'] += 1
        stats['success_rate'] = (stats['success_rate'] * (stats['count'] - 1) + pattern['success']) / stats['count']
        stats['examples'].append({
            'natural_query': pattern['natural_query'],
            'sql_query': pattern['sql_query'],
            'timestamp': pattern['timestamp']
        })
        
        # Keep only the last 5 examples
        if len(stats['examples']) > 5:
            stats['examples'] = stats['examples'][-5:]
    
    def analyze_query_patterns(self):
        """Analyze query patterns and provide insights."""
        insights = {
            'total_patterns': len(self.query_patterns),
            'total_queries': len(self.training_data),
            'success_rate': 0,
            'common_patterns': [],
            'problematic_patterns': []
        }
        
        if not self.query_patterns:
            return insights
        
        # Calculate overall success rate
        success_count = sum(1 for q in self.training_data if q['success'])
        insights['success_rate'] = success_count / len(self.training_data)
        
        # Analyze patterns
        for pattern_key, stats in self.query_patterns.items():
            pattern_info = {
                'pattern': pattern_key,
                'count': stats['count'],
                'success_rate': stats['success_rate'],
                'example': stats['examples'][-1]['natural_query']
            }
            
            if stats['success_rate'] >= 0.8:
                insights['common_patterns'].append(pattern_info)
            elif stats['success_rate'] < 0.5:
                insights['problematic_patterns'].append(pattern_info)
        
        # Sort patterns by count
        insights['common_patterns'].sort(key=lambda x: x['count'], reverse=True)
        insights['problematic_patterns'].sort(key=lambda x: x['count'], reverse=True)
        
        return insights
    
    def get_similar_queries(self, query):
        """Find similar successful queries from training data."""
        query_lower = query.lower()
        components = self._extract_query_components(query_lower)
        
        similar_queries = []
        for pattern in self.training_data:
            if pattern['success']:
                similarity_score = self._calculate_similarity(components, pattern['components'])
                if similarity_score > 0.5:  # Threshold for similarity
                    similar_queries.append({
                        'natural_query': pattern['natural_query'],
                        'sql_query': pattern['sql_query'],
                        'similarity': similarity_score
                    })
        
        # Sort by similarity score
        similar_queries.sort(key=lambda x: x['similarity'], reverse=True)
        return similar_queries[:3]  # Return top 3 similar queries
    
    def _calculate_similarity(self, components1, components2):
        """Calculate similarity between two query components."""
        total_weight = 0
        similarity_score = 0
        
        # Weights for different components
        weights = {
            'select_terms': 0.3,
            'where_terms': 0.3,
            'order_terms': 0.2,
            'aggregation_terms': 0.2
        }
        
        for component, weight in weights.items():
            set1 = set(components1[component])
            set2 = set(components2[component])
            
            if set1 or set2:  # If either set has terms
                intersection = len(set1.intersection(set2))
                union = len(set1.union(set2))
                if union > 0:
                    similarity_score += weight * (intersection / union)
                total_weight += weight
        
        return similarity_score / total_weight if total_weight > 0 else 0 

    def analyze_with_mistral(self, query, sql_result):
        """Analyze query using Mistral model integration."""
        try:
            # Prepare query analysis context
            context = {
                'natural_query': query,
                'generated_sql': sql_result,
                'patterns_used': self._extract_query_components(query),
                'similar_queries': self.get_similar_queries(query)
            }
            
            # Add insights from pattern analysis
            insights = self.analyze_query_patterns()
            context['pattern_insights'] = insights
            
            # Analyze query complexity
            complexity_score = self._analyze_query_complexity(query)
            context['complexity'] = {
                'score': complexity_score,
                'level': self._get_complexity_level(complexity_score)
            }
            
            # Get improvement suggestions
            suggestions = self._get_query_suggestions(context)
            
            return {
                'analysis': context,
                'suggestions': suggestions,
                'success_probability': self._calculate_success_probability(context)
            }
            
        except Exception as e:
            print(f"Error in Mistral analysis: {str(e)}")
            return None
    
    def _analyze_query_complexity(self, query):
        """Analyze the complexity of a natural language query."""
        complexity_score = 0
        query_lower = query.lower()
        
        # Check for complex patterns
        if any(word in query_lower for word in ['group', 'having', 'join', 'nested']):
            complexity_score += 2
        
        # Check for multiple conditions
        condition_count = query_lower.count('and') + query_lower.count('or')
        complexity_score += min(condition_count, 3)
        
        # Check for aggregations
        if any(agg in query_lower for agg in ['average', 'sum', 'count', 'maximum', 'minimum']):
            complexity_score += 1
        
        # Check for ordering
        if any(word in query_lower for word in ['order', 'sort', 'arrange']):
            complexity_score += 1
        
        return min(complexity_score, 10)  # Cap at 10
    
    def _get_complexity_level(self, score):
        """Convert complexity score to level."""
        if score <= 2:
            return 'Simple'
        elif score <= 5:
            return 'Moderate'
        elif score <= 8:
            return 'Complex'
        else:
            return 'Very Complex'
    
    def _get_query_suggestions(self, context):
        """Generate suggestions for query improvement."""
        suggestions = []
        
        # Check for missing components
        components = context['patterns_used']
        if not components['select_terms']:
            suggestions.append("Consider specifying which columns you want to select")
        
        # Check complexity
        if context['complexity']['level'] in ['Complex', 'Very Complex']:
            suggestions.append("Consider breaking down the query into simpler parts")
        
        # Check similar queries
        if context['similar_queries']:
            best_match = context['similar_queries'][0]
            if best_match['similarity'] > 0.8:
                suggestions.append(f"Similar successful query found: '{best_match['natural_query']}'")
        
        # Check pattern insights
        insights = context['pattern_insights']
        if insights['problematic_patterns']:
            suggestions.append("This query pattern has had low success rates in the past")
        
        return suggestions
    
    def _calculate_success_probability(self, context):
        """Calculate the probability of successful query generation."""
        probability = 0.5  # Base probability
        
        # Adjust based on complexity
        complexity_adjustments = {
            'Simple': 0.3,
            'Moderate': 0.1,
            'Complex': -0.1,
            'Very Complex': -0.3
        }
        probability += complexity_adjustments.get(context['complexity']['level'], 0)
        
        # Adjust based on similar queries
        if context['similar_queries']:
            best_match = context['similar_queries'][0]
            probability += min(best_match['similarity'] * 0.2, 0.2)
        
        # Adjust based on pattern insights
        insights = context['pattern_insights']
        if insights['common_patterns']:
            probability += 0.1
        if insights['problematic_patterns']:
            probability -= 0.1
        
        return max(min(probability, 1.0), 0.0)  # Ensure between 0 and 1 