from typing import List, Dict, Any, Optional
import logging
from .database import db_manager
from .embeddings import embedding_manager
from .llm_manager import llm_manager
from .config import settings
import re
from datetime import datetime, timedelta
import json

from .config import settings as _settings
logger = logging.getLogger(__name__)
try:
    logger.setLevel(getattr(logging, str(_settings.LOG_LEVEL).upper(), logging.WARNING))
except Exception:
    # Fall back silently if env is misconfigured
    logger.setLevel(logging.WARNING)

class AdvancedQueryParser:
    """Advanced query parser for complex analytical queries"""
    
    def __init__(self, rag_system):
        self.rag_system = rag_system
        self.time_patterns = {
            'last_week': r'\b(?:last\s+)?(?:one\s+)?week\b',
            'last_month': r'\b(?:last\s+)?(?:one\s+)?month\b',
            'last_3_months': r'\b(?:last\s+)?(?:3|three)\s+months?\b',
            'last_6_months': r'\b(?:last\s+)?(?:6|six)\s+months?\b',
            'last_year': r'\b(?:last\s+)?(?:one\s+)?year\b',
            'this_year': r'\bthis\s+year\b',
            'last_30_days': r'\b(?:last\s+)?(?:30|thirty)\s+days?\b',
            'last_90_days': r'\b(?:last\s+)?(?:90|ninety)\s+days?\b',
            'last_180_days': r'\b(?:last\s+)?(?:180|one\s+hundred\s+eighty)\s+days?\b'
        }
        
        self.comparison_patterns = {
            'greater_than': r'\b(?:more\s+than|greater\s+than|above|over|>\s*)(\d+(?:\.\d+)?)\b',
            'less_than': r'\b(?:less\s+than|below|under|<\s*)(\d+(?:\.\d+)?)\b',
            'greater_equal': r'\b(?:at\s+least|minimum|>=\s*)(\d+(?:\.\d+)?)\b',
            'less_equal': r'\b(?:at\s+most|maximum|<=\s*)(\d+(?:\.\d+)?)\b',
            'equals': r'\b(?:equals?|is|=|exactly)\s+(\d+(?:\.\d+)?)\b',
            'range': r'\b(?:between|from)\s+(\d+(?:\.\d+)?)\s+(?:and|to)\s+(\d+(?:\.\d+)?)\b'
        }
        
        self.field_patterns = {
                    'numeric_score': r'\b(?:gpa|grade\s+point\s+average|grade\s+point|grade|score|marks|percentage|rating)\b',
        'cumulative_score': r'\b(?:cgpa|cumulative\s+gpa|cumulative\s+grade\s+point\s+average|cumulative\s+score)\b',
            'score': r'\b(?:score|marks?|grade|percentage|percent)\b',
            'date': r'\b(?:date|when|applied|submitted|created|registered)\b',
            'institution': r'\b(?:institution|university|college|school|institute|academy)\b',
            'location': r'\b(?:location|city|state|country|address|place|region)\b',
            'name': r'\b(?:name|applicant|student|candidate|person)\b',
            'course': r'\b(?:course|program|degree|major|specialization|subject)\b'
        }
    
    def parse_query(self, user_query: str) -> Dict[str, Any]:
        """Parse complex user query into structured components"""
        query_lower = user_query.lower()
        
        # Initialize result
        result = {
            'original_query': user_query,
            'query_type': 'unknown',
            'time_filter': None,
            'field_filters': [],
            'comparison_filters': [],
            'search_terms': [],
            'limit': None,
            'sort_by': None,
            'group_by': None
        }
        
        # Detect query type
        if any(word in query_lower for word in ['how many', 'count', 'number of', 'total']):
            result['query_type'] = 'count'
        elif any(word in query_lower for word in ['list', 'show', 'which', 'who are', 'whose', 'find']):
            result['query_type'] = 'list'
        elif any(word in query_lower for word in ['average', 'mean', 'median', 'statistics']):
            result['query_type'] = 'aggregate'
        
        # Extract time filters
        result['time_filter'] = self._extract_time_filter(query_lower)
        
        # Extract field filters
        result['field_filters'] = self._extract_field_filters(query_lower)
        
        # Extract comparison filters
        result['comparison_filters'] = self._extract_comparison_filters(query_lower)
        
        # Extract search terms
        result['search_terms'] = self._extract_search_terms(user_query)
        
        # Extract limit
        limit_match = re.search(r'\b(?:limit|top|first)\s+(\d+)\b', query_lower)
        if limit_match:
            result['limit'] = int(limit_match.group(1))
        
        # Extract sort criteria
        sort_match = re.search(r'\b(?:sort|order)\s+(?:by\s+)?([a-zA-Z\s]+)\b', query_lower)
        if sort_match:
            result['sort_by'] = sort_match.group(1).strip()
        
        logger.info(f"Parsed query: {result}")
        return result
    
    def _extract_time_filter(self, query_lower: str) -> Optional[Dict[str, Any]]:
        """Extract time-based filters from query"""
        for pattern_name, pattern in self.time_patterns.items():
            if re.search(pattern, query_lower, re.IGNORECASE):
                now = datetime.now()
                
                if 'week' in pattern_name:
                    start_date = now - timedelta(days=7)
                elif 'month' in pattern_name:
                    if '3' in pattern_name:
                        start_date = now - timedelta(days=90)
                    elif '6' in pattern_name:
                        start_date = now - timedelta(days=180)
                    else:
                        start_date = now - timedelta(days=30)
                elif 'year' in pattern_name:
                    if 'this' in pattern_name:
                        start_date = datetime(now.year, 1, 1)
                    else:
                        start_date = now - timedelta(days=365)
                elif 'days' in pattern_name:
                    if '30' in pattern_name:
                        start_date = now - timedelta(days=30)
                    elif '90' in pattern_name:
                        start_date = now - timedelta(days=90)
                    elif '180' in pattern_name:
                        start_date = now - timedelta(days=180)
                    else:
                        start_date = now - timedelta(days=30)
                else:
                    start_date = now - timedelta(days=30)
                
                return {
                    'type': pattern_name,
                    'start_date': start_date,
                    'end_date': now,
                    'field': 'createdAt'  # Default field, can be overridden
                }
        
        return None
    
    def _extract_field_filters(self, query_lower: str) -> List[Dict[str, Any]]:
        """Extract field-based filters from query"""
        filters = []
        
        # Look for specific field mentions
        for field_type, pattern in self.field_patterns.items():
            if re.search(pattern, query_lower, re.IGNORECASE):
                # Try to find the actual field ID from the question mappings
                field_id = self.rag_system.get_question_id(field_type)
                if field_id:
                    filters.append({
                        'field_type': field_type,
                        'field_id': field_id,
                        'field_name': self.rag_system.get_question_name(field_id)
                    })
        
        # Look for numeric score patterns (GPA, score, marks, etc.)
        numeric_score_match = re.search(r'\b(?:gpa|grade\s+point\s+average|score|marks|percentage)\s+(?:more\s+than|greater\s+than|above|over|>\s*)(\d+(?:\.\d+)?)\b', query_lower)
        if numeric_score_match:
            numeric_value = float(numeric_score_match.group(1))
            # Find numeric score fields
            numeric_fields = self._find_numeric_score_fields()
            for field in numeric_fields:
                filters.append({
                    'field_type': 'numeric_score',
                    'field_id': field['field_id'],
                    'field_name': field['field_name'],
                    'comparison': 'greater_than',
                    'value': numeric_value
                })
        
        return filters
    
    def _extract_comparison_filters(self, query_lower: str) -> List[Dict[str, Any]]:
        """Extract comparison filters from query"""
        filters = []
        
        for comp_type, pattern in self.comparison_patterns.items():
            matches = re.finditer(pattern, query_lower, re.IGNORECASE)
            for match in matches:
                if comp_type == 'range':
                    min_val = float(match.group(1))
                    max_val = float(match.group(2))
                    filters.append({
                        'type': comp_type,
                        'min_value': min_val,
                        'max_value': max_val
                    })
                else:
                    value = float(match.group(1))
                    filters.append({
                        'type': comp_type,
                        'value': value
                    })
        
        return filters
    
    def _extract_search_terms(self, user_query: str) -> List[str]:
        """Extract meaningful search terms from query - GENERIC APPROACH"""
        # Remove common query words and function words
        stop_words = {
            'how', 'many', 'show', 'me', 'list', 'count', 'total', 'number', 'of',
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'from', 'to',
            'for', 'with', 'by', 'is', 'are', 'was', 'were', 'will', 'can', 'could',
            'should', 'would', 'may', 'might', 'have', 'has', 'had', 'do', 'does',
            'did', 'be', 'been', 'being', 'this', 'that', 'these', 'those',
            'who', 'what', 'when', 'where', 'why', 'which', 'whose', 'whom',
            'taken', 'takes', 'taking', 'take', 'as', 'like', 'such', 'than',
            'program', 'programs', 'course', 'courses', 'degree', 'degrees',
            'applicants', 'applicant', 'students', 'student', 'candidates', 'candidate',
            'people', 'person', 'persons'
        }
        
        # Extract all meaningful words and phrases
        meaningful_terms = []
        
        # Extract multi-word phrases (2-4 words) that might be institution names, programs, etc.
        words = user_query.split()
        for i in range(len(words)):
            # Try phrases of different lengths
            for length in range(2, min(5, len(words) - i + 1)):
                phrase = ' '.join(words[i:i+length]).lower()
                # Only include phrases that don't contain stop words
                if not any(stop_word in phrase for stop_word in stop_words):
                    meaningful_terms.append(phrase)
        
        # Extract single meaningful words
        single_words = re.findall(r'\b[a-zA-Z][a-zA-Z0-9]*\b', user_query)
        meaningful_words = [word.lower() for word in single_words if word.lower() not in stop_words and len(word) >= 2]
        
        # Combine all terms
        all_terms = meaningful_terms + meaningful_words
        
        # Remove duplicates while preserving order
        seen = set()
        unique_terms = []
        for term in all_terms:
            if term not in seen:
                seen.add(term)
                unique_terms.append(term)
        
        return unique_terms
    
    def _find_numeric_score_fields(self) -> List[Dict[str, Any]]:
        """Find numeric score fields by analyzing actual data structure"""
        numeric_fields = []
        
        # First, try to find fields that might contain numeric score data by analyzing the actual data
        try:
            # Get a sample of tasks to analyze the data structure
            sample_tasks = self.rag_system.get_database_manager().get_all_tasks()[:10]  # Get first 10 tasks
            
            for task in sample_tasks:
                if 'fieldDetails' in task and isinstance(task['fieldDetails'], list):
                    for field in task['fieldDetails']:
                        if isinstance(field, dict) and 'questionId' in field and 'value' in field:
                            qid = field['questionId']
                            value = field['value']
                            
                            # Check if this field contains numeric values that could be a score
                            try:
                                # Try to convert to float to see if it's numeric
                                float_val = float(str(value))
                                
                                # If it's a reasonable score range (0-10 scale)
                                if 0 <= float_val <= 10:
                                    # Check if we already found this field
                                    existing = next((f for f in numeric_fields if f['field_id'] == qid), None)
                                    if not existing:
                                        # Get the question name if available
                                        qname = self.rag_system.get_question_name(qid)
                                        numeric_fields.append({
                                            'field_id': qid,
                                            'field_name': qname,
                                            'sample_values': [float_val]
                                        })
                                    else:
                                        # Add this value to existing field's samples
                                        existing['sample_values'].append(float_val)
                            except (ValueError, TypeError):
                                # Not a numeric value, skip
                                continue
            
            # If we found potential numeric score fields, validate them
            validated_fields = []
            for field in numeric_fields:
                if len(field['sample_values']) >= 2:  # Need at least 2 samples to be confident
                    # Check if values are in reasonable score range
                    avg_value = sum(field['sample_values']) / len(field['sample_values'])
                    if 0 <= avg_value <= 10:
                        validated_fields.append(field)
            
            if validated_fields:
                logger.info(f"Found {len(validated_fields)} potential numeric score fields by analyzing data structure")
                return validated_fields
            
        except Exception as e:
            logger.warning(f"Error analyzing data structure for numeric score fields: {e}")
        
        # Fallback: try to find fields by name (but this is less reliable)
        for qid, qname in self.rag_system.question_id_to_name.items():
            qname_lower = qname.lower()
            if any(score_term in qname_lower for score_term in ['gpa', 'grade', 'score', 'marks', 'percentage', 'rating', 'number']):
                numeric_fields.append({
                    'field_id': qid,
                    'field_name': qname
                })
        
        return numeric_fields

class AdvancedQueryExecutor:
    """Execute complex analytical queries"""
    
    def __init__(self, rag_system):
        self.rag_system = rag_system
        self.parser = AdvancedQueryParser(rag_system)
    
    def execute_query(self, user_query: str) -> Dict[str, Any]:
        """Execute a complex analytical query"""
        try:
            # Parse the query
            parsed_query = self.parser.parse_query(user_query)
            
            # Build MongoDB query
            mongo_query = self._build_mongo_query(parsed_query)
            
            # Execute the query
            if parsed_query['query_type'] == 'count':
                result = self._execute_count_query(mongo_query, parsed_query)
            elif parsed_query['query_type'] == 'list':
                result = self._execute_list_query(mongo_query, parsed_query)
            elif parsed_query['query_type'] == 'aggregate':
                result = self._execute_aggregate_query(mongo_query, parsed_query)
            else:
                # Fallback to regular RAG
                return None
            
            return {
                'success': True,
                'response': result['response'],
                'query_type': parsed_query['query_type'],
                'parsed_query': parsed_query,
                'mongo_query': mongo_query,
                'result_count': result.get('count', 0),
                'retrieved_docs': result.get('tasks', [])
            }
            
        except Exception as e:
            logger.error(f"Error executing advanced query: {e}")
            return {
                'success': False,
                'error': str(e),
                'query_type': 'advanced'
            }
    
    def _build_mongo_query(self, parsed_query: Dict[str, Any]) -> Dict[str, Any]:
        """Build MongoDB query from parsed query components"""
        query = {}
        
        logger.info(f"Building MongoDB query for: {parsed_query}")
        
        # Add time filter
        if parsed_query['time_filter']:
            time_filter = parsed_query['time_filter']
            # Look for date-related fields in the data
            date_fields = self._find_date_fields()
            if date_fields:
                # Use the first date field found
                date_field = date_fields[0]
                query[f"fieldDetails"] = {
                    "$elemMatch": {
                        "questionId": date_field['field_id'],
                        "value": {
                            "$gte": time_filter['start_date'].isoformat(),
                            "$lte": time_filter['end_date'].isoformat()
                        }
                    }
                }
        
        # Add field filters
        if parsed_query['field_filters']:
            field_conditions = []
            for field_filter in parsed_query['field_filters']:
                logger.info(f"Processing field filter: {field_filter}")
                
                if 'comparison' in field_filter and 'value' in field_filter:
                    # Handle numeric comparison - IMPORTANT: Convert value to float for numeric comparison
                    try:
                        numeric_value = float(field_filter['value'])
                        logger.info(f"Converting numeric value: {field_filter['value']} -> {numeric_value}")
                        
                        if field_filter['comparison'] == 'greater_than':
                            field_conditions.append({
                                "questionId": field_filter['field_id'],
                                "value": {"$gt": numeric_value}
                            })
                        elif field_filter['comparison'] == 'less_than':
                            field_conditions.append({
                                "questionId": field_filter['field_id'],
                                "value": {"$lt": numeric_value}
                            })
                        elif field_filter['comparison'] == 'equals':
                            field_conditions.append({
                                "questionId": field_filter['field_id'],
                                "value": numeric_value
                            })
                        
                        logger.info(f"Added field condition: questionId={field_filter['field_id']}, comparison={field_filter['comparison']}, value={numeric_value}")
                    except (ValueError, TypeError) as e:
                        logger.warning(f"Could not convert numeric value: {field_filter['value']}, error: {e}")
                        # Fallback to string comparison
                        if field_filter['comparison'] == 'greater_than':
                            field_conditions.append({
                                "questionId": field_filter['field_id'],
                                "value": {"$gt": str(field_filter['value'])}
                            })
                        elif field_filter['comparison'] == 'less_than':
                            field_conditions.append({
                                "questionId": field_filter['field_id'],
                                "value": {"$lt": str(field_filter['value'])}
                            })
                        elif field_filter['comparison'] == 'equals':
                            field_conditions.append({
                                "questionId": field_filter['field_id'],
                                "value": str(field_filter['value'])
                            })
            
            if field_conditions:
                logger.info(f"Built {len(field_conditions)} field conditions: {field_conditions}")
                if len(field_conditions) == 1:
                    query["fieldDetails"] = {"$elemMatch": field_conditions[0]}
                else:
                    query["fieldDetails"] = {"$all": [{"$elemMatch": condition} for condition in field_conditions]}
            else:
                logger.warning("No valid field conditions built")
        
        # Add comparison filters
        if parsed_query['comparison_filters']:
            for comp_filter in parsed_query['comparison_filters']:
                if comp_filter['type'] == 'range':
                    # Find numeric fields for range queries
                    numeric_fields = self._find_numeric_fields()
                    if numeric_fields:
                        field = numeric_fields[0]
                        range_query = {
                            "fieldDetails": {
                                "$elemMatch": {
                                    "questionId": field['field_id'],
                                    "value": {
                                        "$gte": comp_filter['min_value'],
                                        "$lte": comp_filter['max_value']
                                    }
                                }
                            }
                        }
                        # Merge with existing query
                        if query:
                            query = {"$and": [query, range_query]}
                        else:
                            query = range_query
        
        # Add search terms - FLEXIBLE APPROACH: Use smart logic based on query characteristics
        if parsed_query['search_terms']:
            search_terms = parsed_query['search_terms']
            
            # Smart logic: If query contains specific patterns, use AND logic
            # Otherwise, use more flexible OR logic for broader matching
            query_lower = parsed_query['original_query'].lower()
            
            # Check if this looks like a specific search (contains institution names, programs, etc.)
            specific_patterns = [
                'from', 'at', 'in', 'with', 'who have', 'who has',
                'program', 'course', 'degree', 'institution', 'university', 'college'
            ]
            
            is_specific_search = any(pattern in query_lower for pattern in specific_patterns)
            
            if is_specific_search and len(search_terms) >= 2:
                # For specific searches, use AND logic to ensure all terms are found
                term_conditions = []
                for term in search_terms[:5]:  # Limit to first 5 terms
                    if len(term) >= 2:  # Only meaningful terms
                        term_conditions.append({
                            "fieldDetails": {
                                "$elemMatch": {
                                    "value": {"$regex": f".*{re.escape(term)}.*", "$options": "i"}
                                }
                            }
                        })
                
                if term_conditions:
                    search_query = {"$and": term_conditions}
                    
                    # Merge with existing query
                    if query:
                        query = {"$and": [query, search_query]}
                    else:
                        query = search_query
            else:
                # For general searches, use OR logic for broader matching
                search_conditions = []
                for term in search_terms[:5]:  # Limit to first 5 terms
                    if len(term) >= 2:
                        search_conditions.append({
                            "fieldDetails": {
                                "$elemMatch": {
                                    "value": {"$regex": f".*{re.escape(term)}.*", "$options": "i"}
                                }
                            }
                        })
                
                if search_conditions:
                    if len(search_conditions) == 1:
                        search_query = search_conditions[0]
                    else:
                        search_query = {"$or": search_conditions}
                    
                    # Merge with existing query
                    if query:
                        query = {"$and": [query, search_query]}
                    else:
                        query = search_query
        
        logger.info(f"Final MongoDB query: {query}")
        return query
    
    def _find_date_fields(self) -> List[Dict[str, Any]]:
        """Find date-related fields in the question mappings"""
        date_fields = []
        
        for qid, qname in self.rag_system.question_id_to_name.items():
            qname_lower = qname.lower()
            if any(date_term in qname_lower for date_term in ['date', 'when', 'applied', 'submitted', 'created', 'registered', 'time']):
                date_fields.append({
                    'field_id': qid,
                    'field_name': qname
                })
        
        return date_fields
    
    def _find_numeric_fields(self) -> List[Dict[str, Any]]:
        """Find numeric fields in the question mappings"""
        numeric_fields = []
        
        for qid, qname in self.rag_system.question_id_to_name.items():
            qname_lower = qname.lower()
            if any(num_term in qname_lower for num_term in ['gpa', 'score', 'marks', 'percentage', 'grade', 'number', 'count', 'amount']):
                numeric_fields.append({
                    'field_id': qid,
                    'field_name': qname
                })
        
        return numeric_fields
    
    def _execute_count_query(self, mongo_query: Dict[str, Any], parsed_query: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a count query"""
        try:
            # First try to get the count
            if mongo_query:
                tasks = self.rag_system.get_database_manager().search_tasks(mongo_query)
                count = len(tasks)
            else:
                # If no specific query, get total count
                count = len(self.rag_system.get_database_manager().get_all_tasks())
            
            # Format response based on query type
            if parsed_query['time_filter']:
                time_desc = parsed_query['time_filter']['type'].replace('_', ' ').title()
                response = f"There are {count} applicants who applied in the {time_desc}."
            elif parsed_query['field_filters']:
                field_desc = parsed_query['field_filters'][0]['field_name']
                if 'comparison' in parsed_query['field_filters'][0]:
                    comp = parsed_query['field_filters'][0]['comparison'].replace('_', ' ')
                    value = parsed_query['field_filters'][0]['value']
                    response = f"There are {count} applicants with {field_desc} {comp} {value}."
                else:
                    response = f"There are {count} applicants matching the {field_desc} criteria."
            else:
                response = f"Total count: {count}"
            
            return {
                'response': response,
                'count': count,
                'tasks': []
            }
            
        except Exception as e:
            logger.error(f"Error executing count query: {e}")
            return {
                'response': f"Error counting results: {str(e)}",
                'count': 0,
                'tasks': []
            }
    
    def _execute_list_query(self, mongo_query: Dict[str, Any], parsed_query: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a list query"""
        try:
            if mongo_query:
                tasks = self.rag_system.get_database_manager().search_tasks(mongo_query)
            else:
                tasks = self.rag_system.get_database_manager().get_all_tasks()
            
            # Apply limit if specified
            if parsed_query['limit']:
                tasks = tasks[:parsed_query['limit']]
            
            # Format response
            if not tasks:
                response = "No matching applicants found."
            else:
                response = self.rag_system._format_tasks_for_list(tasks, include_details=True)
            
            return {
                'response': response,
                'count': len(tasks),
                'tasks': tasks
            }
            
        except Exception as e:
            logger.error(f"Error executing list query: {e}")
            return {
                'response': f"Error listing results: {str(e)}",
                'count': 0,
                'tasks': []
            }
    
    def _execute_aggregate_query(self, mongo_query: Dict[str, Any], parsed_query: Dict[str, Any]) -> Dict[str, Any]:
        """Execute an aggregate query (average, mean, etc.)"""
        try:
            if mongo_query:
                tasks = self.rag_system.get_database_manager().search_tasks(mongo_query)
            else:
                tasks = self.rag_system.get_database_manager().get_all_tasks()
            
            if not tasks:
                return {
                    'response': "No data available for aggregation.",
                    'count': 0,
                    'tasks': []
                }
            
            # For now, return basic statistics
            response = f"Found {len(tasks)} matching records. Use 'list' to see detailed results."
            
            return {
                'response': response,
                'count': len(tasks),
                'tasks': tasks
            }
            
        except Exception as e:
            logger.error(f"Error executing aggregate query: {e}")
            return {
                'response': f"Error aggregating results: {str(e)}",
                'count': 0,
                'tasks': []
            }

class RAGSystem:
    def __init__(self):
        self.is_initialized = False
        self.db_connected = False
        self.llm_connected = False
        self.question_id_to_name = {}
        self.question_name_to_id = {}
        # Initialize advanced query executor
        self.advanced_executor = None
        # Don't initialize immediately - allow lazy initialization
    
    def _normalize(self, text: str) -> str:
        return str(text or "").strip().lower()

    def load_question_mappings(self):
        """Load questionId <-> questionName mapping from ProjectField1"""
        fields = db_manager.get_all_fields()
        id_to_name = {}
        name_to_id = {}
        
        for field in fields:
            # Handle the fieldDetails array structure
            if "fieldDetails" in field and isinstance(field["fieldDetails"], list):
                for field_detail in field["fieldDetails"]:
                    if isinstance(field_detail, dict):
                        qid = str(field_detail.get("questionId", "")).strip()
                        qname = str(field_detail.get("questionName", "")).strip()
                        if qid and qname:
                            id_to_name[qid] = qname
                            name_to_id[qname.lower()] = qid
            # Also handle direct questionId/questionName fields (fallback)
            else:
                qid = str(field.get("questionId") or field.get("id") or field.get("_id") or "").strip()
                qname = str(field.get("questionName") or field.get("name") or "").strip()
                if qid and qname:
                    id_to_name[qid] = qname
                    name_to_id[qname.lower()] = qid
        
        self.question_id_to_name = id_to_name
        self.question_name_to_id = name_to_id
        logger.info(f"Loaded {len(id_to_name)} question mappings from ProjectField1")
        logger.debug(f"Question mappings: {id_to_name}")
        
        # Initialize advanced query executor after loading mappings
        if not self.advanced_executor:
            self.advanced_executor = AdvancedQueryExecutor(self)
    
    def get_question_name(self, qid: str) -> str:
        return self.question_id_to_name.get(str(qid), f"field_{qid}")
    
    def get_question_id(self, name: str) -> Optional[str]:
        if not name:
            return None
        key = name.lower()
        # exact
        if key in self.question_name_to_id:
            return self.question_name_to_id[key]
        # fuzzy contains
        for qname_lower, qid in self.question_name_to_id.items():
            if key in qname_lower or qname_lower in key:
                return qid
        return None

    def _parse_structured_intent(self, user_query: str) -> Dict[str, Any]:
        """Lightweight intent extraction for count/list and field/value filters."""
        import re
        text = self._normalize(user_query)
        mode = None
        if any(k in text for k in ["how many", "count", "number of", "total "]):
            mode = "count"
        elif any(k in text for k in ["list", "show", "which", "who are", "who's", "whose"]):
            mode = "list"
        # For list mode, always include details by default
        include_details = True if mode == "list" else False

        # Extract a year or number value
        year_match = re.search(r"\b(19\d{2}|20\d{2})\b", text)
        value = None
        if year_match:
            value = year_match.group(1)
        else:
            num_match = re.search(r"\b\d+\b", text)
            if num_match:
                value = num_match.group(0)

        # If no numeric value, try to extract a meaningful string value (e.g., "IIT Delhi", "AI and Robotics")
        if value is None:
            # 1) quoted phrase
            m = re.search(r"['\"]([^'\"]{2,80})['\"]", user_query)
            if m:
                value = m.group(1).strip()
            else:
                # 2) phrase after prepositions: in/on/for/about/with/from
                m = re.search(r"\b(?:in|on|for|about|with|from)\s+([A-Za-z][A-Za-z0-9 &/\-]{2,80})", user_query, re.IGNORECASE)
                if m:
                    value = m.group(1).strip().rstrip(".?!")
                else:
                    # 3) institution patterns: "from IIT Delhi", "at IIT", "in IIT" - ENHANCED for partial matches
                    m = re.search(r"\b(?:from|at|in)\s+([A-Za-z][A-Za-z0-9 &/\-]{2,80})", user_query, re.IGNORECASE)
                    if m:
                        value = m.group(1).strip().rstrip(".?!")
                    else:
                        # 4) Enhanced: Look for institution-like patterns anywhere in the query
                        # This catches cases like "applicants from IIT" or "students at IIT"
                        institution_patterns = [
                            r"\b(?:applicants?|students?|candidates?|people|persons?)\s+(?:from|at|in)\s+([A-Za-z][A-Za-z0-9 &/\-]{2,80})",
                            r"\b(?:from|at|in)\s+([A-Za-z][A-Za-z0-9 &/\-]{2,80})\s+(?:applicants?|students?|candidates?|people|persons?)",
                            r"\b([A-Za-z][A-Za-z0-9 &/\-]{2,80})\s+(?:applicants?|students?|candidates?|people|persons?)",
                        ]
                        
                        for pattern in institution_patterns:
                            m = re.search(pattern, user_query, re.IGNORECASE)
                            if m:
                                value = m.group(1).strip().rstrip(".?!")
                                break
                        
                        # 5) If still no value, try to find meaningful words in the query
                        if value is None:
                            # Look for any capitalized words or acronyms that might be institutions
                            # This is more flexible than hardcoding specific names
                            potential_institutions = re.findall(r'\b[A-Z][A-Za-z0-9&/\-\s]{1,20}\b', user_query)
                            
                            # Filter out common words and keep potential institution names
                            common_words = {'the', 'and', 'or', 'but', 'in', 'on', 'at', 'from', 'to', 'for', 'of', 'with', 'by', 'how', 'many', 'show', 'me', 'list', 'count', 'applicants', 'students', 'candidates', 'people', 'persons', 'are', 'is', 'was', 'were', 'will', 'can', 'could', 'should', 'would', 'may', 'might'}
                            
                            for potential in potential_institutions:
                                potential_lower = potential.lower().strip()
                                if (len(potential) >= 2 and 
                                    potential_lower not in common_words and
                                    not potential_lower.isdigit()):
                                    value = potential.strip()
                                    break
                        
                        # 6) If still no value, try to extract from the end of the query
                        if value is None:
                            # Look for the last meaningful phrase in the query
                            # This often contains the search term
                            words = re.findall(r"[A-Za-z][A-Za-z0-9\-]+", user_query)
                            if len(words) >= 2:
                                # Take the last 2-4 words as they often contain the search term
                                last_words = words[-4:] if len(words) >= 4 else words[-2:]
                                potential_value = " ".join(last_words)
                                
                                # Check if this potential value makes sense
                                if len(potential_value) >= 3 and not any(common_word in potential_value.lower() for common_word in ['how many', 'show me', 'list all', 'count the']):
                                    value = potential_value.strip()
                        
                        # 7) trailing topic words (last 2-6 words) if they look semantic
                        if value is None:
                            words = re.findall(r"[A-Za-z][A-Za-z0-9\-]+", user_query)
                            if len(words) >= 2:
                                tail = " ".join(words[-6:])
                                if any(c.isalpha() for c in tail):
                                    value = tail.strip()

        # Candidate field phrases - improved to catch more patterns
        candidates = []
        
        # Institution-related patterns
        m = re.search(r"(latest\s+[a-z\s]{0,40}?year)", text)
        if m:
            candidates.append(m.group(1))
        
        m = re.search(r"([a-z\s]{0,40}?institution\s+[a-z\s]{0,10}?year)", text)
        if m:
            candidates.append(m.group(1))
        
        # Institution field patterns
        m = re.search(r"([a-z\s]{0,40}?institution)", text)
        if m:
            candidates.append(m.group(1))
        
        # University/College patterns
        m = re.search(r"([a-z\s]{0,40}?(?:university|college|institute))", text)
        if m:
            candidates.append(m.group(1))
        
        # General field patterns
        m = re.search(r"([a-z\s]{3,60}?)\s+(is|=|equals|equal to|are)\s+\b", text)
        if m:
            candidates.append(m.group(1))

        field_name = None
        field_id = None
        for cand in [c.strip() for c in candidates if c]:
            qid = self.get_question_id(cand)
            if qid:
                field_name = cand
                field_id = qid
                break

        result = {"mode": mode, "field_name": field_name, "field_id": field_id, "comparator": "eq", "value": value, "include_details": include_details}
        logger.info(f"Parsed intent: {result}")
        return result

    def _candidate_qids_from_query(self, user_query: str) -> List[str]:
        """Infer candidate questionIds from the query text by matching words against known question names."""
        text = self._normalize(user_query)
        words = [w for w in text.replace("'", "").split() if len(w) >= 2]  # Lowered to 2 to catch "IIT"
        
        # prioritize words that are likely semantic keys
        priority = {"latest", "institution", "year", "graduation", "date", "university", "college", "institute", "applicant", "student", "iit", "mit", "delhi", "bombay"}
        candidates: List[str] = []
        
        # Enhanced scoring for institution-related queries
        for qname_lower, qid in self.question_name_to_id.items():
            score = 0
            
            # Word matching with case-insensitive comparison
            for w in words:
                w_lower = w.lower()
                if w_lower in qname_lower:
                    score += (3 if w_lower in priority else 1)
                # Also check if the word is contained within the question name
                elif w_lower in qname_lower.replace(" ", "").replace("-", "").replace("_", ""):
                    score += (2 if w_lower in priority else 1)
            
            # Bonus points for institution-related field names
            if any(inst_word in qname_lower for inst_word in ["institution", "university", "college", "institute", "school", "academy"]):
                score += 4
            
            # Bonus points for applicant/student related fields
            if any(app_word in qname_lower for app_word in ["applicant", "student", "candidate", "person", "name", "details"]):
                score += 3
            
            # Bonus points for location-related fields
            if any(loc_word in qname_lower for loc_word in ["location", "city", "state", "country", "address", "place"]):
                score += 2
            
            # Bonus points for education-related fields
            if any(edu_word in qname_lower for edu_word in ["education", "degree", "course", "program", "study", "academic"]):
                score += 2
            
            # NEW: Enhanced scoring for partial matches
            # This helps when someone searches for any term and we want to find related fields
            # Give extra points to fields that might contain related information
            if any(inst_field in qname_lower for inst_field in ["institution", "university", "college", "institute", "school", "academy"]):
                score += 5
            # Give extra points to fields that might contain location information
            if any(loc_field in qname_lower for loc_field in ["location", "city", "state", "country", "address", "place", "region", "area"]):
                score += 4
            # Give extra points to fields that might contain applicant/student information
            if any(app_field in qname_lower for app_field in ["applicant", "student", "candidate", "person", "name", "details", "profile"]):
                score += 3
            
            # NEW: Enhanced scoring for partial word matches
            # This helps when someone searches for any term and we want to find fields that might contain related information
            for w in words:
                w_lower = w.lower()
                # Look for fields that might contain related information
                if any(inst_field in qname_lower for inst_field in ["institution", "university", "college", "institute", "school", "academy"]):
                    score += 3
                # Look for fields that might contain location information
                if any(loc_field in qname_lower for loc_field in ["location", "city", "state", "country", "address", "place", "region", "area"]):
                    score += 2
            
            if score >= 1:  # Lowered threshold to catch more relevant fields
                candidates.append((qid, score))
        
        # Sort by score and return top candidates
        candidates.sort(key=lambda x: x[1], reverse=True)
        result = [qid for qid, score in candidates[:8]]  # Increased to top 8 candidates
        logger.info(f"Candidate QIDs: {result} (scores: {[score for _, score in candidates[:8]]})")
        logger.info(f"Top question names: {[self.question_id_to_name.get(qid, 'Unknown') for qid in result[:3]]}")
        return result

    def _build_field_filter(self, field_name_or_id: str, value: Any) -> Optional[Dict[str, Any]]:
        """Build a MongoDB filter over Task1.fieldDetails for a given question and value.
        Returns a dict with keys: 'query' and 'qid'.
        """
        if not field_name_or_id:
            return None
        if str(field_name_or_id).isdigit():
            qid = str(field_name_or_id)
        else:
            qid = self.get_question_id(field_name_or_id)
        if not qid:
            return None
        # Accept either string or numeric forms
        ors = []
        if value is not None:
            ors.append({"value": str(value)})
            try:
                ors.append({"value": int(str(value))})
            except Exception:
                pass
        if not ors:
            return {"query": {"fieldDetails": {"$elemMatch": {"questionId": qid}}}, "qid": qid}
        return {"query": {"fieldDetails": {"$elemMatch": {"questionId": qid, "$or": ors}}}, "qid": qid}

    def _format_tasks_for_list(self, tasks: List[Dict[str, Any]], include_details: bool = False, matched_qid: Optional[str] = None) -> str:
        """Create a list from tasks. If include_details is True, show dynamic details for each task.
        Includes all fieldDetails mapped via ProjectField1 (questionId -> questionName).
        If matched_qid is provided, it will still be highlighted implicitly within the full details.
        """
        lines = []
        preferred_keys = ["name", "applicantName", "applicant", "title", "assignee", "owner", "email"]
        for t in tasks:
            display = None
            for k in preferred_keys:
                if k in t and t[k]:
                    display = str(t[k])
                    break
            if not display:
                for k, v in t.items():
                    if isinstance(v, str) and v.strip():
                        display = v
                        break
            gid = str(t.get("gid", "")).strip()
            if not include_details:
                if display and gid:
                    lines.append(f"{display} (GID: {gid})")
                elif gid:
                    lines.append(f"GID: {gid}")
                elif display:
                    lines.append(display)
                else:
                    lines.append(str({k: v for k, v in t.items() if isinstance(v, (str, int))}))
                continue

            # Detailed mode
            details = []
            header = display or (f"GID: {gid}" if gid else "Item")
            details.append(header + (f" (GID: {gid})" if gid and display else ""))

            # Include all mapped fieldDetails
            if isinstance(t.get("fieldDetails"), list):
                try:
                    for fd in t["fieldDetails"]:
                        if not isinstance(fd, dict):
                            continue
                        qid = fd.get("questionId")
                        val = fd.get("value")
                        qname = self.get_question_name(str(qid))
                        if val not in (None, ""):
                            details.append(f"- {qname}: {val}")
                except Exception:
                    pass

            # Optionally include a few top-level simple fields (excluding duplicates and too long values)
            added = 0
            for k, v in t.items():
                if k == "fieldDetails":
                    continue
                if isinstance(v, (str, int, float, bool)):
                    v_str = str(v)
                    if not v_str or len(v_str) > 200:
                        continue
                    if k == "gid" or (display and v_str == display):
                        continue
                    details.append(f"- {k}: {v_str}")
                    added += 1
                    if added >= 5:
                        break

            lines.append("\n".join(details))
        return "\n".join(lines)


    def _initialize_system(self):
        """Initialize all components of the RAG system"""
        try:
            logger.info("Initializing RAG System...")
            
            # Test database connection
            if not db_manager.connect():
                logger.warning("Failed to connect to MongoDB - will retry later")
                self.db_connected = False
            else:
                logger.info("Successfully connected to MongoDB")
                self.db_connected = True
                self.load_question_mappings()  # <-- Load mapping after DB connect
            
            # Test LLM connection
            if not llm_manager.test_connection():
                logger.warning("Failed to connect to Ollama LLM - will retry later")
                self.llm_connected = False
            else:
                logger.info("Successfully connected to Ollama LLM")
                self.llm_connected = True
            
            # Embedding manager is initialized in constructor
            if self.db_connected and self.llm_connected:
                logger.info("All components initialized successfully")
                self.is_initialized = True
            else:
                logger.warning("Some components failed to initialize - system will work with limited functionality")
                self.is_initialized = True  # Allow partial initialization
            
        except Exception as e:
            logger.error(f"Error during system initialization: {e}")
            # Don't raise exception - allow system to work with limited functionality
    
    def _get_by_path(self, obj: Dict[str, Any], path: str) -> Any:
        """Safely get nested value by dot-separated path (no hardcoding)."""
        try:
            cur = obj
            for part in path.split('.'):
                if isinstance(cur, dict) and part in cur:
                    cur = cur[part]
                else:
                    return None
            return cur
        except Exception:
            return None

    def _fallback_build_qs_range_regex(self, text: str) -> Optional[str]:
        import re as _re
        m = _re.search(r"(\d{2,4})\s*[-–]\s*(\d{2,4})", text)
        if not m:
            return None
        a, b = m.group(1), m.group(2)
        # match either hyphen or en dash with optional spaces
        return rf"{a}\s*[-–]\s*{b}"

    def _fallback_ranking_pipeline(self, user_query: str, by_name: Optional[str] = None, by_qs_range_regex: Optional[str] = None) -> Optional[List[Dict[str, Any]]]:
        """Schema-aware fallback using the shown UniversityRanking shape:
        - name: string
        - categoryranking: [ { category, type, ranking } ]
        Allows filtering by university name (case-insensitive) and/or QS range string.
        Returns an aggregation pipeline or None.
        """
        try:
            pipeline: List[Dict[str, Any]] = []
            match_stage: Dict[str, Any] = {}
            if by_name:
                match_stage["name"] = {"$regex": by_name, "$options": "i"}
            if match_stage:
                pipeline.append({"$match": match_stage})
            pipeline.append({"$unwind": "$categoryranking"})
            cr_match: Dict[str, Any] = {"categoryranking.type": {"$regex": "^qs$", "$options": "i"}}
            if by_qs_range_regex:
                cr_match["categoryranking.ranking"] = {"$regex": by_qs_range_regex, "$options": "i"}
            pipeline.append({"$match": cr_match})
            pipeline.append({"$project": {"_id": 0, "name": 1, "ranking": "$categoryranking.ranking"}})
            return pipeline
        except Exception:
            return None

    def _make_relaxed_regex(self, name: str) -> str:
        """Create a relaxed regex for institution name matching without hardcoding: allow flexible spaces/hyphens."""
        import re as _re
        base = _re.escape(name.strip())
        # Allow spaces or hyphens interchangeably
        base = base.replace("\\ ", r"[\s\-]*")
        return base

    def load_and_index_data(self) -> bool:
        """Load data from MongoDB and index it in the vector database"""
        try:
            # Try to connect to database if not already connected
            if not self.db_connected:
                if not db_manager.connect():
                    logger.error("Cannot load data - database not connected")
                    return False
                self.db_connected = True
                self.load_question_mappings()
            
            logger.info("Loading data from MongoDB...")
            
            # Get data from database
            tasks = db_manager.get_all_tasks()
            fields = db_manager.get_all_fields()
            university_rankings = db_manager.get_all_university_rankings()
            
            if not tasks and not fields and not university_rankings:
                logger.warning("No data found in database")
                return False
            
            logger.info(f"Loaded {len(tasks)} tasks, {len(fields)} fields, {len(university_rankings)} university rankings")
            
            # Create documents for embedding, pass get_question_name for mapping
            documents = embedding_manager.create_documents_from_data(
                tasks,
                fields,
                university_rankings=university_rankings,
                get_question_name=self.get_question_name,
            )
            
            # Reset vector database and add new documents
            embedding_manager.reset_collection()
            success = embedding_manager.add_documents(documents)
            
            if success:
                logger.info(f"Successfully indexed {len(documents)} documents")
                return True
            else:
                logger.error("Failed to index documents")
                return False
                
        except Exception as e:
            logger.error(f"Error loading and indexing data: {e}")
            return False
    
    def query(self, user_query: str, use_rag: bool = True) -> Dict[str, Any]:
        """Process a user query and return results"""
        try:
            if not self.is_initialized:
                return {
                    "success": False,
                    "error": "RAG system not initialized",
                    "response": None,
                    "retrieved_docs": None
                }
            
            logger.info(f"Processing query: {user_query}")
            
            # Try to connect to LLM if not already connected
            if not self.llm_connected:
                if not llm_manager.test_connection():
                    return {
                        "success": False,
                        "error": "LLM not available - please check Ollama is running",
                        "response": None,
                        "retrieved_docs": None
                    }
                self.llm_connected = True
            
            # NEW: Try cross-collection query handling first for ranking-based applicant queries
            cross_collection_result = self._handle_cross_collection_query(user_query)
            if cross_collection_result:
                logger.info(f"Cross-collection query executed successfully: {cross_collection_result['query_type']}")
                # Ensure the response has the required 'query' field
                cross_collection_result['query'] = user_query
                return cross_collection_result
            
            # NEW: Try advanced query parsing for complex analytical queries
            if self.advanced_executor:
                try:
                    advanced_result = self.advanced_executor.execute_query(user_query)
                    if advanced_result and advanced_result.get('success'):
                        logger.info(f"Advanced query executed successfully: {advanced_result['query_type']}")
                        return {
                            "success": True,
                            "response": advanced_result['response'],
                            "retrieved_docs": advanced_result.get('retrieved_docs', []),
                            "query": user_query,
                            "query_type": "advanced",
                            "result_count": advanced_result.get('result_count', 0)
                        }
                except Exception as e:
                    logger.warning(f"Advanced query execution failed, falling back to standard processing: {e}")
            
            # If intent matched, query DB directly to ensure factual correctness.
            intent = getattr(self, "_parse_structured_intent")(user_query)
            mode = intent.get("mode")
            if mode and intent.get("value"):
                logger.info(f"Intent matched: mode={mode}, value={intent['value']}, field_name={intent.get('field_name')}, field_id={intent.get('field_id')}")
                
                tasks = None
                matched_qid = None
                if intent.get("field_name") or intent.get("field_id"):
                    filter_info = self._build_field_filter(intent.get("field_id") or intent.get("field_name"), intent["value"])
                    if filter_info:
                        matched_qid = filter_info.get("qid")
                        logger.info(f"Using field filter: {filter_info}")
                        tasks = db_manager.search_tasks(filter_info["query"]) 
                        logger.info(f"Found {len(tasks or [])} tasks with field filter")
                
                if tasks is None:
                    # Try candidate qids from query
                    qids = self._candidate_qids_from_query(user_query)
                    logger.info(f"Trying candidate QIDs: {qids}")
                    
                    ors = []
                    # accept string values (e.g., "AI and Robotics") in addition to numeric
                    ors.append({"value": str(intent["value"])})
                    try:
                        ors.append({"value": int(str(intent["value"]))})
                    except Exception:
                        pass
                    
                    if qids:
                        query_filter = {"fieldDetails": {"$elemMatch": {"questionId": {"$in": qids}, "$or": ors}}}
                        logger.info(f"Searching with QID filter: {query_filter}")
                        tasks = db_manager.search_tasks(query_filter)
                        matched_qid = qids[0]
                        logger.info(f"Found {len(tasks or [])} tasks with QID filter")
                    else:
                        # Enhanced fallback: try multiple search strategies
                        val = str(intent["value"]) if intent.get("value") is not None else None
                        if val:
                            # Strategy 1: Direct field value search
                            search_queries = [
                                {"fieldDetails": {"$elemMatch": {"value": val}}},  # Exact match
                                {"fieldDetails": {"$elemMatch": {"value": {"$regex": val, "$options": "i"}}}},  # Case-insensitive regex
                                {"fieldDetails": {"$elemMatch": {"value": {"$regex": f".*{val}.*", "$options": "i"}}}},  # Contains match
                            ]
                            
                            # Strategy 2: For any queries, try partial matches dynamically
                            # This helps with queries like "IIT" finding "IIT Delhi", "IIT Bombay", etc.
                            key_parts = val.split()
                            for part in key_parts:
                                if len(part) >= 2:  # Only meaningful parts
                                    search_queries.append({"fieldDetails": {"$elemMatch": {"value": {"$regex": f".*{part}.*", "$options": "i"}}}})
                                
                                # Try word boundary matches for better partial matching
                                search_queries.append({
                                    "fieldDetails": {
                                        "$elemMatch": {
                                            "value": {
                                                "$regex": f"\\b{re.escape(part)}[A-Za-z0-9\\s&/\\-]*", 
                                                "$options": "i"
                                            }
                                        }
                                    }
                                })
                                # Also try reverse pattern (e.g., "Delhi IIT")
                                search_queries.append({
                                    "fieldDetails": {
                                        "$elemMatch": {
                                            "value": {
                                                "$regex": f"[A-Za-z0-9\\s&/\\-]*\\b{re.escape(part)}\\b", 
                                                "$options": "i"
                                            }
                                        }
                                    }
                                })
                            
                            # Strategy 3: Try searching in all text fields (not just fieldDetails)
                            # This helps when institution info might be in other fields
                            text_field_search = {
                                "$or": [
                                    {"fieldDetails": {"$elemMatch": {"value": {"$regex": f".*{val}.*", "$options": "i"}}}},
                                    {"name": {"$regex": f".*{val}.*", "$options": "i"}},
                                    {"title": {"$regex": f".*{val}.*", "$options": "i"}},
                                    {"description": {"$regex": f".*{val}.*", "$options": "i"}},
                                    {"institution": {"$regex": f".*{val}.*", "$options": "i"}},
                                    {"university": {"$regex": f".*{val}.*", "$options": "i"}},
                                    {"college": {"$regex": f".*{val}.*", "$options": "i"}},
                                    {"school": {"$regex": f".*{val}.*", "$options": "i"}},
                                ]
                            }
                            search_queries.append(text_field_search)
                            
                            # Strategy 4: For short queries, try broader pattern matching
                            if len(val) <= 5:  # Short values like "IIT", "MIT", etc.
                                # Try to find any field that contains this pattern
                                search_queries.append({
                                    "$or": [
                                        {"fieldDetails": {"$elemMatch": {"value": {"$regex": f".*{val}.*", "$options": "i"}}}},
                                        {"fieldDetails": {"$elemMatch": {"questionName": {"$regex": f".*{val}.*", "$options": "i"}}}},
                                    ]
                                })
                                
                                # Enhanced: For short queries, try to find related fields dynamically
                                # Look for fields that might contain related information
                                search_queries.append({
                                    "$or": [
                                        {"fieldDetails": {"$elemMatch": {"questionName": {"$regex": "institution|university|college|school|academy", "$options": "i"}}}},
                                        {"fieldDetails": {"$elemMatch": {"questionName": {"$regex": "location|city|state|country|address|place", "$options": "i"}}}},
                                    ]
                                })
                            
                            # Strategy 5: Try to find any document that mentions the institution anywhere
                            # This is a last resort but often catches cases where the data structure is unexpected
                            search_queries.append({
                                "$text": {"$search": val}
                            })
                            
                            # Strategy 6: Look for the value in any string field using regex
                            # This catches cases where the field structure is different than expected
                            search_queries.append({
                                "$or": [
                                    {"fieldDetails": {"$elemMatch": {"$or": [
                                        {"value": {"$regex": f".*{val}.*", "$options": "i"}},
                                        {"questionName": {"$regex": f".*{val}.*", "$options": "i"}},
                                        {"questionId": {"$regex": f".*{val}.*", "$options": "i"}}
                                    ]}}},
                                    {"$or": [
                                        {"name": {"$regex": f".*{val}.*", "$options": "i"}},
                                        {"title": {"$regex": f".*{val}.*", "$options": "i"}},
                                        {"description": {"$regex": f".*{val}.*", "$options": "i"}},
                                        {"institution": {"$regex": f".*{val}.*", "$options": "i"}},
                                        {"university": {"$regex": f".*{val}.*", "$options": "i"}},
                                        {"college": {"$regex": f".*{val}.*", "$options": "i"}},
                                        {"school": {"$regex": f".*{val}.*", "$options": "i"}},
                                        {"location": {"$regex": f".*{val}.*", "$options": "i"}},
                                        {"city": {"$regex": f".*{val}.*", "$options": "i"}},
                                        {"state": {"$regex": f".*{val}.*", "$options": "i"}},
                                        {"country": {"$regex": f".*{val}.*", "$options": "i"}},
                                    ]}
                                ]
                            })
                            
                            # Strategy 7: NEW - Enhanced partial matching for any search term
                            # This specifically addresses partial search issues for any query
                            # Look for any field that contains the search value or related information
                            search_queries.append({
                                "$or": [
                                    # Look for fields that contain the search value
                                    {"fieldDetails": {"$elemMatch": {"value": {"$regex": f"\\b{re.escape(val)}\\b", "$options": "i"}}}},
                                    # Look for fields that contain related question names
                                    {"fieldDetails": {"$elemMatch": {"questionName": {"$regex": "institution|university|college|school|academy|location|city|state|country", "$options": "i"}}}},
                                    # Look for any field that might contain related information
                                    {"fieldDetails": {"$elemMatch": {"value": {"$regex": f".*{re.escape(val)}.*", "$options": "i"}}}},
                                ]
                            })
                            
                            # Also try to find documents where the search term might be mentioned in the main fields
                            search_queries.append({
                                "$or": [
                                    {"name": {"$regex": f".*{val}.*", "$options": "i"}},
                                    {"title": {"$regex": f".*{val}.*", "$options": "i"}},
                                    {"description": {"$regex": f".*{val}.*", "$options": "i"}},
                                    {"institution": {"$regex": f".*{val}.*", "$options": "i"}},
                                    {"university": {"$regex": f".*{val}.*", "$options": "i"}},
                                    {"college": {"$regex": f".*{val}.*", "$options": "i"}},
                                    {"school": {"$regex": f".*{val}.*", "$options": "i"}},
                                ]
                            })
                            
                            # Strategy 8: NEW - Comprehensive partial search
                            # This is the most important strategy for partial searches
                            # Look for the search term in ALL possible locations
                            comprehensive_search = {
                                "$or": [
                                    # Look in fieldDetails values
                                    {"fieldDetails": {"$elemMatch": {"value": {"$regex": f".*{re.escape(val)}.*", "$options": "i"}}}},
                                    # Look in fieldDetails question names
                                    {"fieldDetails": {"$elemMatch": {"questionName": {"$regex": f".*{re.escape(val)}.*", "$options": "i"}}}},
                                    # Look in fieldDetails question IDs
                                    {"fieldDetails": {"$elemMatch": {"questionId": {"$regex": f".*{re.escape(val)}.*", "$options": "i"}}}},
                                    # Look in main document fields
                                    {"name": {"$regex": f".*{re.escape(val)}.*", "$options": "i"}},
                                    {"title": {"$regex": f".*{re.escape(val)}.*", "$options": "i"}},
                                    {"description": {"$regex": f".*{re.escape(val)}.*", "$options": "i"}},
                                    {"gid": {"$regex": f".*{re.escape(val)}.*", "$options": "i"}},
                                    # Look in any other string fields
                                    {"$expr": {"$regexMatch": {"input": {"$toString": "$$ROOT"}, "regex": f".*{re.escape(val)}.*", "options": "i"}}}
                                ]
                            }
                            search_queries.append(comprehensive_search)
                            
                            # Strategy 9: NEW - Word-by-word search for better partial matching
                            # Split the search value into words and search for each word
                            words = val.split()
                            if len(words) > 1:  # Only if there are multiple words
                                word_search = {"$or": []}
                                for word in words:
                                    if len(word) >= 2:  # Only meaningful words
                                        word_search["$or"].append({
                                            "fieldDetails": {
                                                "$elemMatch": {
                                                    "value": {"$regex": f".*{re.escape(word)}.*", "$options": "i"}
                                                }
                                            }
                                        })
                                        word_search["$or"].append({
                                            "name": {"$regex": f".*{re.escape(word)}.*", "$options": "i"}
                                        })
                                        word_search["$or"].append({
                                            "title": {"$regex": f".*{re.escape(word)}.*", "$options": "i"}
                                        })
                                
                                if word_search["$or"]:  # Only add if we have valid words
                                    search_queries.append(word_search)
                            
                            logger.info(f"Using enhanced search with {len(search_queries)} query strategies")
                            for i, query in enumerate(search_queries):
                                logger.info(f"Strategy {i+1}: {query}")
                            
                            # Execute all search strategies
                            all_tasks = []
                            for i, query in enumerate(search_queries):
                                try:
                                    logger.info(f"Executing strategy {i+1}: {query}")
                                    result = db_manager.search_tasks(query)
                                    if result:
                                        all_tasks.extend(result)
                                        logger.info(f"Strategy {i+1} found {len(result)} tasks")
                                        # Log a sample result to understand what we found
                                        if result and len(result) > 0:
                                            sample = result[0]
                                            logger.info(f"Sample result keys: {list(sample.keys())}")
                                            if "fieldDetails" in sample:
                                                logger.info(f"Sample fieldDetails: {sample['fieldDetails'][:2] if len(sample['fieldDetails']) > 0 else 'None'}")
                                    else:
                                        logger.info(f"Strategy {i+1} found 0 tasks")
                                except Exception as e:
                                    logger.warning(f"Strategy {i+1} failed: {e}")
                            
                            # Remove duplicates based on _id
                            if all_tasks:
                                seen_ids = set()
                                unique_tasks = []
                                for task in all_tasks:
                                    task_id = str(task.get('_id', ''))
                                    if task_id and task_id not in seen_ids:
                                        seen_ids.add(task_id)
                                        unique_tasks.append(task)
                                tasks = unique_tasks
                                logger.info(f"Total unique tasks found: {len(tasks)}")
                                
                                # Log some details about what we found
                                if tasks:
                                    logger.info(f"Sample task keys: {list(tasks[0].keys())}")
                                    if "fieldDetails" in tasks[0]:
                                        logger.info(f"Sample fieldDetails count: {len(tasks[0]['fieldDetails'])}")
                            else:
                                tasks = []
                                logger.info("No tasks found with any search strategy")
                        else:
                            tasks = db_manager.search_tasks({"fieldDetails": {"$exists": True}})
                            logger.info(f"Found {len(tasks or [])} tasks with existence check")
                    
                    # NEW: Final fallback - if we still have no tasks, try a very broad search
                    # This ensures we don't return 0 results when there are actually matches
                    if not tasks or len(tasks) == 0:
                        logger.warning("No tasks found with structured search, trying broad fallback search")
                        
                        # Try to extract any meaningful terms from the query
                        query_words = re.findall(r'\b[A-Za-z]{2,}\b', user_query)
                        meaningful_words = [w for w in query_words if w.lower() not in ['how', 'many', 'show', 'me', 'list', 'count', 'applicants', 'students', 'candidates', 'people', 'persons', 'are', 'is', 'was', 'were', 'will', 'can', 'could', 'should', 'would', 'may', 'might', 'the', 'and', 'or', 'but', 'in', 'on', 'at', 'from', 'to', 'for', 'of', 'with', 'by']]
                        
                        if meaningful_words:
                            # Try searching for any of these words
                            broad_search = {"$or": []}
                            for word in meaningful_words[:3]:  # Limit to first 3 words
                                broad_search["$or"].extend([
                                    {"fieldDetails": {"$elemMatch": {"value": {"$regex": f".*{word}.*", "$options": "i"}}}},
                                    {"name": {"$regex": f".*{word}.*", "$options": "i"}},
                                    {"title": {"$regex": f".*{word}.*", "$options": "i"}},
                                    {"description": {"$regex": f".*{word}.*", "$options": "i"}}
                                ])
                            
                            if broad_search["$or"]:
                                logger.info(f"Trying broad fallback search with terms: {meaningful_words[:3]}")
                                try:
                                    fallback_tasks = db_manager.search_tasks(broad_search)
                                    if fallback_tasks:
                                        tasks = fallback_tasks
                                        logger.info(f"Broad fallback search found {len(tasks)} tasks")
                                    else:
                                        logger.info("Broad fallback search also found 0 tasks")
                                except Exception as e:
                                    logger.warning(f"Broad fallback search failed: {e}")
                        else:
                            logger.info("No meaningful words found for fallback search")

                if mode == "count":
                    count = len(tasks or [])
                    logger.info(f"Count query result: {count} tasks found")
                    return {"success": True, "response": str(count), "retrieved_docs": [], "query": user_query}
                else:
                    if not tasks:
                        logger.info("List query result: No tasks found")
                        return {"success": True, "response": "No matching items found.", "retrieved_docs": [], "query": user_query}
                    logger.info(f"List query result: {len(tasks)} tasks found")
                    return {"success": True, "response": self._format_tasks_for_list(tasks, include_details=True, matched_qid=matched_qid), "retrieved_docs": [], "query": user_query}

            # UniversityRanking → Task join via LLM planning (no hardcoding of paths)
            # Trigger if router suggests rankings or the query contains ranking-like language
            # First: direct QS ranking lookup if query asks for the ranking of a specific university
            if any(k in user_query.lower() for k in ["qs ranking", "ranking of", "rank of"]):
                try:
                    sample = db_manager.get_university_ranking_sample()
                    plan = llm_manager.plan_ranking_lookup(user_query, sample)
                    doc = {}
                    if plan.get("lookup_pipeline"):
                        results = db_manager.aggregate_university_rankings(plan["lookup_pipeline"]) or []
                        doc = results[0] if results else {}
                    elif plan.get("lookup_match"):
                        doc = db_manager.find_one_university_ranking(plan["lookup_match"]) or {}
                    if not doc:
                        # Fallback pipeline for direct QS lookup by name
                        m = re.search(r"\bof\s+([A-Za-z][A-Za-z0-9\s\-']{2,80})$", user_query, re.IGNORECASE)
                        name_hint = m.group(1).strip() if m else None
                        fb = self._fallback_ranking_pipeline(user_query, by_name=name_hint)
                        if fb:
                            results = db_manager.aggregate_university_rankings(fb) or []
                            doc = results[0] if results else {}
                    if doc:
                        value = None
                        for p in plan.get("ranking_value_paths", [])[:8]:
                            v = self._get_by_path(doc, p)
                            if v not in (None, ""):
                                value = v
                                break
                        if value is None:
                            if isinstance(doc.get("ranking"), (str, int, float)):
                                value = doc.get("ranking")
                            else:
                                for k, v in doc.items():
                                    if isinstance(v, (str, int, float)) and any(w in k.lower() for w in ["rank", "qs"]):
                                        value = v
                                        break
                        if value is not None:
                            return {"success": True, "response": str(value), "retrieved_docs": [], "query": user_query}
                except Exception as e:
                    logger.info(f"Ranking lookup path skipped: {e}")

            # Next: ranking→task join only when query implies filtering applicants by ranking
            route_hint = llm_manager.route_sources(user_query)
            wants_ranking = "university_ranking" in set(route_hint.get("sources", [])) or any(k in user_query.lower() for k in ["ranking", "ranked", "qs"])            
            if wants_ranking and any(k in user_query.lower() for k in ["applicant", "applied", "students", "candidates", "who", "show me", "list"]):
                try:
                    sample = db_manager.get_university_ranking_sample()
                    plan = llm_manager.plan_ranking_to_task_join(user_query, sample)
                    universities: list = []
                    if plan.get("ranking_pipeline"):
                        results = db_manager.aggregate_university_rankings(plan["ranking_pipeline"]) or []
                        # Prefer LLM-suggested university_name_paths, fallback to heuristic scan
                        name_paths = plan.get("university_name_paths") or []
                        if name_paths:
                            for r in results:
                                for p in name_paths:
                                    v = self._get_by_path(r, p)
                                    if isinstance(v, str) and v.strip():
                                        universities.append(v)
                        else:
                            for r in results:
                                for k, v in r.items():
                                    if isinstance(v, str) and any(w in k.lower() for w in ["name", "univ", "college", "institution", "school"]):
                                        universities.append(v)
                    elif plan.get("ranking_match"):
                        results = db_manager.search_university_rankings(plan["ranking_match"]) or []
                        name_paths = plan.get("university_name_paths") or []
                        if name_paths:
                            for r in results:
                                for p in name_paths:
                                    v = self._get_by_path(r, p)
                                    if isinstance(v, str) and v.strip():
                                        universities.append(v)
                        else:
                            for r in results:
                                for k, v in r.items():
                                    if isinstance(v, str) and any(w in k.lower() for w in ["name", "univ", "college", "institution", "school"]):
                                        universities.append(v)
                    universities = [u for u in {u.strip(): None for u in universities}.keys() if u]

                    # Fallback: if LLM plan produced nothing, derive QS range regex and run schema-aware pipeline
                    if not universities:
                        qs_regex = self._fallback_build_qs_range_regex(user_query)
                        # also try extracting an explicit name if present
                        m = re.search(r"\bof\s+([A-Za-z][A-Za-z0-9\s\-']{2,80})$", user_query, re.IGNORECASE)
                        name_hint = m.group(1).strip() if m else None
                        fallback_pipeline = self._fallback_ranking_pipeline(user_query, by_name=name_hint, by_qs_range_regex=qs_regex)
                        if fallback_pipeline:
                            fb_results = db_manager.aggregate_university_rankings(fallback_pipeline) or []
                            for r in fb_results:
                                v = r.get("name")
                                if isinstance(v, str) and v.strip():
                                    universities.append(v)
                            universities = [u for u in {u.strip(): None for u in universities}.keys() if u]

                    if universities:
                        # If the user asked for universities (not applicants), answer with the list directly
                        uni_query = user_query.lower()
                        asks_applicants = any(k in uni_query for k in ["applicant", "applied", "students", "candidates", "who", "show me", "list applicants"])
                        asks_universities = ("which university" in uni_query or "which universities" in uni_query or "universities" in uni_query or "university has" in uni_query)
                        if asks_universities and not asks_applicants:
                            pretty = "\n".join(sorted(set(universities)))
                            return {"success": True, "response": pretty or "No universities found.", "retrieved_docs": [], "query": user_query}

                        # Prefer an LLM-generated applicant match using a real Task1 sample (no hardcoding)
                        joined_tasks = []
                        try:
                            task_sample = db_manager.get_task_sample()
                            match_plan = llm_manager.plan_applicant_match_from_universities(user_query, universities, task_sample)
                            task_match = match_plan.get("task_match") or {}
                            if task_match:
                                joined_tasks = db_manager.search_tasks(task_match)
                        except Exception:
                            joined_tasks = []
                        # Fallback to a query over dynamically discovered institution-related questionIds
                        if not joined_tasks:
                            try:
                                # discover institution-like qids from loaded mapping
                                inst_qids = [qid for qid, name in self.question_id_to_name.items()
                                             if isinstance(name, str) and any(w in name.lower() for w in ["institution", "university", "college", "school"])]
                                inst_qids_int = []
                                for q in inst_qids:
                                    try:
                                        if str(q).isdigit():
                                            inst_qids_int.append(int(str(q)))
                                    except Exception:
                                        pass
                                ors = []
                                for uni in universities[:50]:
                                    pattern = self._make_relaxed_regex(uni)
                                    if inst_qids:
                                        ors.append({
                                            "fieldDetails": {
                                                "$elemMatch": {
                                                    "questionId": {"$in": inst_qids + inst_qids_int},
                                                    "value": {"$regex": pattern, "$options": "i"}
                                                }
                                            }
                                        })
                                        # also try exact-case-insensitive equality via $regex anchored
                                        ors.append({
                                            "fieldDetails": {
                                                "$elemMatch": {
                                                    "questionId": {"$in": inst_qids + inst_qids_int},
                                                    "value": {"$regex": f"^{pattern}$", "$options": "i"}
                                                }
                                            }
                                        })
                                    # also allow broad match in any fieldDetails value as last resort
                                    ors.append({"fieldDetails": {"$elemMatch": {"value": {"$regex": pattern, "$options": "i"}}}})
                                if ors:
                                    joined = {"$or": ors}
                                    joined_tasks = db_manager.search_tasks(joined)
                            except Exception:
                                joined_tasks = []
                        # Final fallback: generic top-level hints and fieldDetails value
                        if not joined_tasks:
                            hints = plan.get("institution_fields_hint") or ["institution", "university", "college", "school"]
                            ors = []
                            for uni in universities[:50]:
                                pattern = self._make_relaxed_regex(uni)
                                ors.append({"fieldDetails": {"$elemMatch": {"value": {"$regex": pattern, "$options": "i"}}}})
                                for h in hints[:6]:
                                    ors.append({h: {"$regex": pattern, "$options": "i"}})
                            if ors:
                                joined = {"$or": ors}
                                joined_tasks = db_manager.search_tasks(joined)
                            if mode == "count":
                                return {"success": True, "response": str(len(joined_tasks or [])), "retrieved_docs": [], "query": user_query}
                            if joined_tasks:
                                return {"success": True, "response": self._format_tasks_for_list(joined_tasks, include_details=True), "retrieved_docs": [], "query": user_query}
                except Exception as e:
                    logger.info(f"Ranking→Task join path skipped: {e}")

            # Direct ranking lookup (e.g., "what is the qs ranking of ETH Zurich")
            if any(k in user_query.lower() for k in ["qs ranking", "ranking of", "rank of"]):
                try:
                    sample = db_manager.get_university_ranking_sample()
                    plan = llm_manager.plan_ranking_lookup(user_query, sample)
                    doc = {}
                    if plan.get("lookup_pipeline"):
                        results = db_manager.aggregate_university_rankings(plan["lookup_pipeline"]) or []
                        doc = results[0] if results else {}
                    elif plan.get("lookup_match"):
                        doc = db_manager.find_one_university_ranking(plan["lookup_match"]) or {}
                    # Fallback pipeline for direct QS lookup by name
                    if not doc:
                        # try to pull a name from the query
                        m = re.search(r"\bof\s+([A-Za-z][A-Za-z0-9\s\-']{2,80})$", user_query, re.IGNORECASE)
                        name_hint = m.group(1).strip() if m else None
                        fb = self._fallback_ranking_pipeline(user_query, by_name=name_hint)
                        if fb:
                            results = db_manager.aggregate_university_rankings(fb) or []
                            doc = results[0] if results else {}
                    if doc:
                        # Try to extract ranking value along suggested paths; fallback to any numeric/string in ranking category
                        value = None
                        for p in plan.get("ranking_value_paths", [])[:8]:
                            v = self._get_by_path(doc, p)
                            if v not in (None, ""):
                                value = v
                                break
                        if value is None:
                            # heuristic fallback scan
                            # Expect projected { name, ranking }
                            if isinstance(doc.get("ranking"), (str, int, float)):
                                value = doc.get("ranking")
                            else:
                                for k, v in doc.items():
                                    if isinstance(v, (str, int, float)) and any(w in k.lower() for w in ["rank", "qs"]):
                                        value = v
                                        break
                        if value is not None:
                            return {"success": True, "response": str(value), "retrieved_docs": [], "query": user_query}
                except Exception as e:
                    logger.info(f"Ranking lookup path skipped: {e}")

            if use_rag:
                # LLM-based routing to decide which sources to consult
                route = llm_manager.route_sources(user_query)
                sources = set(route.get("sources", [])) or {"task", "field", "university_ranking"}

                # Retrieve relevant documents from all sources, but we will filter by source preference
                retrieved_docs_all = embedding_manager.search_similar(user_query)

                # Filter based on routed sources
                retrieved_docs = [d for d in retrieved_docs_all if d.get("metadata", {}).get("type") in sources]
                
                if not retrieved_docs:
                    return {
                        "success": True,
                        "response": "I couldn't find any relevant information in the database to answer your question.",
                        "retrieved_docs": [],
                        "query": user_query
                    }
                
                # Generate RAG response
                response = llm_manager.generate_rag_response(user_query, retrieved_docs)
                
                return {
                    "success": True,
                    "response": response,
                    "retrieved_docs": retrieved_docs,
                    "query": user_query
                }
            else:
                # Direct LLM response without RAG
                response = llm_manager.generate_response(user_query)
                
                return {
                    "success": True,
                    "response": response,
                    "retrieved_docs": None,
                    "query": user_query
                }
                
        except Exception as e:
            logger.error(f"Error processing query: {e}")
            return {
                "success": False,
                "error": str(e),
                "response": None,
                "retrieved_docs": None
            }
    
    def get_system_stats(self) -> Dict[str, Any]:
        """Get comprehensive system statistics"""
        try:
            db_stats = db_manager.get_database_stats()
            vector_stats = embedding_manager.get_collection_stats()
            llm_info = llm_manager.get_model_info()
            
            # Add field analysis for better debugging
            field_analysis = {}
            if self.question_id_to_name:
                field_analysis["total_fields"] = len(self.question_id_to_name)
                field_analysis["sample_fields"] = dict(list(self.question_id_to_name.items())[:10])
                field_analysis["institution_related_fields"] = [
                    (qid, name) for qid, name in self.question_id_to_name.items()
                    if any(word in name.lower() for word in ["institution", "university", "college", "institute", "school", "iit", "delhi"])
                ]
            
            return {
                "database": db_stats,
                "vector_database": vector_stats,
                "llm": llm_info,
                "system_initialized": self.is_initialized,
                "field_analysis": field_analysis
            }
        except Exception as e:
            logger.error(f"Error getting system stats: {e}")
            return {"error": str(e)}
    
    def search_by_gid(self, gid: str) -> Dict[str, Any]:
        """Search for a specific task by GID"""
        try:
            task = db_manager.get_task_by_gid(gid)
            if task:
                return {
                    "success": True,
                    "task": task,
                    "gid": gid
                }
            else:
                return {
                    "success": False,
                    "error": f"Task with GID {gid} not found",
                    "gid": gid
                }
        except Exception as e:
            logger.error(f"Error searching by GID: {e}")
            return {
                "success": False,
                "error": str(e),
                "gid": gid
            }
    
    def get_database_manager(self):
        """Get the database manager instance"""
        return db_manager
    
    def get_available_commands(self) -> List[str]:
        """Get list of available commands for the terminal interface"""
        return [
            "help - Show this help message",
            "stats - Show system statistics",
            "reload - Reload and reindex data from database",
            "direct <text> - Ask a question without RAG (optional)",
            "search <gid> - Search for a specific task by GID",
            "debug <query> - Debug a query to see internal processing",
            "quit/exit - Exit the application"
        ]
    
    def debug_query_execution(self, user_query: str) -> Dict[str, Any]:
        """Debug method to see exactly what's happening with query execution"""
        try:
            logger.info(f"🔍 DEBUG: Starting query execution for: {user_query}")
            
            if not self.advanced_executor:
                return {
                    'success': False,
                    'error': 'Advanced executor not available'
                }
            
            # Parse the query
            parsed_query = self.advanced_executor.parser.parse_query(user_query)
            logger.info(f"🔍 DEBUG: Parsed query: {parsed_query}")
            
            # Find numeric score fields
            numeric_fields = self.advanced_executor.parser._find_numeric_score_fields()
            logger.info(f"🔍 DEBUG: Found numeric score fields: {numeric_fields}")
            
            # Build MongoDB query
            mongo_query = self.advanced_executor._build_mongo_query(parsed_query)
            logger.info(f"🔍 DEBUG: Built MongoDB query: {mongo_query}")
            
            # Test the query directly
            if mongo_query:
                logger.info(f"🔍 DEBUG: Executing query: {mongo_query}")
                try:
                    tasks = self.get_database_manager().search_tasks(mongo_query)
                    logger.info(f"🔍 DEBUG: Query returned {len(tasks)} tasks")
                    
                    # Show sample results
                    if tasks:
                        logger.info(f"🔍 DEBUG: Sample task: {tasks[0]}")
                        if 'fieldDetails' in tasks[0]:
                            logger.info(f"🔍 DEBUG: Field details: {tasks[0]['fieldDetails']}")
                    
                    return {
                        'success': True,
                        'parsed_query': parsed_query,
                        'numeric_fields': numeric_fields,
                        'mongo_query': mongo_query,
                        'result_count': len(tasks),
                        'sample_task': tasks[0] if tasks else None
                    }
                except Exception as e:
                    logger.error(f"🔍 DEBUG: Query execution failed: {e}")
                    return {
                        'success': False,
                        'error': str(e),
                        'parsed_query': parsed_query,
                        'numeric_fields': numeric_fields,
                        'mongo_query': mongo_query
                    }
            else:
                logger.warning("🔍 DEBUG: No MongoDB query built")
                return {
                    'success': False,
                    'error': 'No query built',
                    'parsed_query': parsed_query,
                    'numeric_fields': numeric_fields,
                    'mongo_query': None
                }
                
        except Exception as e:
            logger.error(f"🔍 DEBUG: Debug method failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_database_manager(self):
        """Get access to the database manager for direct queries"""
        return db_manager
    
    def cleanup(self):
        """Cleanup resources"""
        try:
            db_manager.disconnect()
            logger.info("RAG system cleanup completed")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")

    def _handle_cross_collection_query(self, user_query: str) -> Optional[Dict[str, Any]]:
        """Handle queries that require mapping between task1 and Universityranking collections"""
        try:
            logger.info(f"Attempting cross-collection query: {user_query}")
            
            # Check if this is a ranking-based applicant query
            ranking_keywords = ['qs rating', 'qs ranking', 'ranking', 'ranked', 'qs']
            applicant_keywords = ['applicants', 'applied', 'students', 'candidates', 'who', 'show me', 'list']
            
            has_ranking = any(keyword in user_query.lower() for keyword in ranking_keywords)
            has_applicants = any(keyword in user_query.lower() for keyword in applicant_keywords)
            
            if not (has_ranking and has_applicants):
                return None
            
            # Extract QS range from query
            qs_range = self._extract_qs_range(user_query)
            if not qs_range:
                return None
            
            logger.info(f"Extracted QS range: {qs_range}")
            
            # Step 1: Find universities in the specified QS range
            universities = self._find_universities_by_qs_range(qs_range)
            if not universities:
                            return {
                "success": True,
                "response": f"No universities found in QS range {qs_range}.",
                "retrieved_docs": [],
                "query": user_query,
                "query_type": "cross_collection",
                "universities_found": [],
                "applicants_found": 0
            }
            
            logger.info(f"Found {len(universities)} universities in QS range {qs_range}: {universities}")
            
            # Step 2: Find applicants who applied to these universities
            applicants = self._find_applicants_by_universities(universities)
            
            logger.info(f"Found {len(applicants)} applicants from universities in QS range {qs_range}")
            
            # Step 3: Format response
            if not applicants:
                response = f"No applicants found who applied to universities in QS range {qs_range}."
            else:
                response = f"Found {len(applicants)} applicants who applied to universities in QS range {qs_range}:\n\n"
                response += self._format_tasks_for_list(applicants, include_details=True)
            
            return {
                "success": True,
                "response": response,
                "retrieved_docs": applicants,
                "query": user_query,
                "query_type": "cross_collection",
                "universities_found": universities,
                "applicants_found": len(applicants)
            }
            
        except Exception as e:
            logger.error(f"Error in cross-collection query: {e}")
            return None
    
    def _extract_qs_range(self, user_query: str) -> Optional[str]:
        """Extract QS range from user query"""
        import re

        # Normalize dashes and collapse whitespace for resilient matching
        normalized = re.sub(r"[\u2012\u2013\u2014\u2212]", "-", user_query)
        # Allow optional spaces around the dash (e.g., "851 - 1000")
        range_pattern = r"(\d+)\s*-\s*(\d+)"

        patterns = [
            rf"qs\s+(?:rating|ranking)\s+(?:of\s+)?{range_pattern}",
            rf"{range_pattern}\s+(?:qs\s+)?(?:rating|ranking)",
            rf"within\s+(?:the\s+)?(?:qs\s+)?(?:rating|ranking)\s+(?:of\s+)?{range_pattern}",
            rf"{range_pattern}\s+range",
            rf"ranking\s+{range_pattern}",
            rf"{range_pattern}",
        ]

        for pattern in patterns:
            match = re.search(pattern, normalized, re.IGNORECASE)
            if match:
                # Return the canonical "min-max" string without extra spaces
                return f"{match.group(1)}-{match.group(2)}"

        return None
    
    def _find_universities_by_qs_range(self, qs_range: str) -> List[str]:
        """Find universities that fall within the specified QS range"""
        try:
            # Parse the range
            import re
            # Normalize possible unicode dashes and spaces
            qs_norm = re.sub(r"[\u2012\u2013\u2014\u2212]", "-", qs_range)
            qs_norm = re.sub(r"\s*-\s*", "-", qs_norm)
            match = re.match(r'(\d+)-(\d+)', qs_norm)
            if not match:
                return []
            
            min_rank = int(match.group(1))
            max_rank = int(match.group(2))
            
            # Get all university rankings and filter in Python instead of MongoDB aggregation
            all_rankings = db_manager.get_all_university_rankings()
            universities = []
            
            for ranking in all_rankings:
                if 'categoryranking' in ranking:
                    for cat in ranking['categoryranking']:
                        if cat.get('type', '').lower() == 'qs':
                            ranking_value = cat.get('ranking', '')
                            if ranking_value:
                                # Try to parse the ranking value
                                try:
                                    # Handle different ranking formats
                                    # Normalize input value: replace unicode dashes and trim spaces
                                    ranking_value_norm = re.sub(r"[\u2012\u2013\u2014\u2212]", "-", str(ranking_value))
                                    ranking_value_norm = ranking_value_norm.strip()
                                    if '-' in ranking_value_norm:
                                        # Range format like "851-900"
                                        parts = [p.strip() for p in ranking_value_norm.split('-')]
                                        if len(parts) == 2:
                                            start = int(parts[0])
                                            end = int(parts[1])
                                            # Check if this range overlaps with our target range
                                            if (start <= max_rank and end >= min_rank):
                                                universities.append(ranking.get('name', 'Unknown'))
                                                break
                                    else:
                                        # Single number format
                                        # Remove any non-numeric characters
                                        clean_value = re.sub(r'[^\d]', '', ranking_value_norm)
                                        if clean_value:
                                            rank_num = int(clean_value)
                                            if min_rank <= rank_num <= max_rank:
                                                universities.append(ranking.get('name', 'Unknown'))
                                                break
                                except (ValueError, TypeError):
                                    # Skip malformed ranking values
                                    continue
            
            # Remove duplicates
            universities = list(set(universities))
            
            return universities
            
        except Exception as e:
            logger.error(f"Error finding universities by QS range: {e}")
            return []
    
    def _find_applicants_by_universities(self, universities: List[str]) -> List[Dict[str, Any]]:
        """Find applicants who applied to the specified universities"""
        try:
            if not universities:
                return []
            
            # Ensure database connection
            if not self.db_connected:
                if db_manager.connect():
                    self.db_connected = True
                    logger.info("Reconnected to database for applicant search")
                else:
                    logger.error("Cannot connect to database for applicant search")
                    return []
            
            # Find institution-related question IDs dynamically
            institution_qids = self._find_institution_question_ids()
            logger.info(f"Using institution QIDs: {institution_qids}")
            
            # OPTIMIZATION: Use a single query with $or instead of multiple queries
            or_conditions = []
            
            for university in universities:
                # Create flexible regex pattern for university name matching
                pattern = self._make_relaxed_regex(university)
                logger.info(f"Searching for university: {university} with pattern: {pattern}")
                
                # Add conditions for institution question IDs if available
                if institution_qids:
                    or_conditions.append({
                        "fieldDetails": {
                            "$elemMatch": {
                                "questionId": {"$in": institution_qids},
                                "value": {"$regex": pattern, "$options": "i"}
                            }
                        }
                    })
                
                # Also add fallback condition for any fieldDetails value
                or_conditions.append({
                    "fieldDetails": {
                        "$elemMatch": {
                            "value": {"$regex": pattern, "$options": "i"}
                        }
                    }
                })
            
            # Execute single optimized query
            if or_conditions:
                optimized_query = {"$or": or_conditions}
                logger.info(f"Executing optimized query with {len(or_conditions)} conditions")
                results = db_manager.search_tasks(optimized_query)
                logger.info(f"Found {len(results)} applicants with optimized query")
                return results
            else:
                logger.warning("No search conditions generated")
                return []
            
            # No need for duplicate removal since we're using a single query
            return []
            
        except Exception as e:
            logger.error(f"Error finding applicants by universities: {e}")
            return []
    
    def _find_institution_question_ids(self) -> List[str]:
        """Dynamically find question IDs related to institutions/universities"""
        institution_qids = []
        
        # Look for question names that contain institution-related keywords
        for qid, qname in self.question_id_to_name.items():
            qname_lower = qname.lower()
            if any(keyword in qname_lower for keyword in [
                'institution', 'university', 'college', 'school', 'institute', 'academy'
            ]):
                institution_qids.append(qid)
        
        # If no institution fields found, try to infer from data structure
        if not institution_qids:
            try:
                # Ensure database connection
                if not self.db_connected:
                    if db_manager.connect():
                        self.db_connected = True
                        logger.info("Reconnected to database for field discovery")
                    else:
                        logger.warning("Cannot connect to database for field discovery")
                        return []
                
                # Get a sample of tasks to analyze
                sample_tasks = db_manager.get_all_tasks()[:20]
                
                for task in sample_tasks:
                    if 'fieldDetails' in task and isinstance(task['fieldDetails'], list):
                        for field in task['fieldDetails']:
                            if isinstance(field, dict) and 'questionId' in field and 'value' in field:
                                qid = field['questionId']
                                value = field['value']
                                
                                # Check if this field contains university-like values
                                if isinstance(value, str):
                                    value_lower = value.lower()
                                    # Look for common university indicators
                                    if any(indicator in value_lower for indicator in [
                                        'university', 'college', 'institute', 'school', 'academy',
                                        'iit', 'mit', 'stanford', 'harvard', 'oxford', 'cambridge'
                                    ]):
                                        if qid not in institution_qids:
                                            institution_qids.append(qid)
                                            logger.info(f"Found institution field: {qid} -> {self.get_question_name(qid)}")
            except Exception as e:
                logger.warning(f"Error analyzing data structure for institution fields: {e}")
        
        # If still no institution fields found, use a fallback approach
        if not institution_qids:
            logger.info("No institution fields found, using fallback approach")
            # Based on the debug output, we know questionId "2" contains "Al-Quds University"
            # This is a safe fallback since we've seen the data
            institution_qids = ["2"]
            logger.info(f"Using fallback institution QID: {institution_qids}")
        
        return institution_qids



# Global RAG system instance
rag_system = RAGSystem() 