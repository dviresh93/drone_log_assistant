"""
PX4 Code Processor - Extracts and processes PX4 Autopilot source code
Handles C/C++ files, extracts functions, classes, and meaningful code chunks
"""

import os
import re
import logging
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import hashlib

logger = logging.getLogger(__name__)

class PX4Processor:
    """
    Processor for PX4 Autopilot source code.
    Extracts functions, classes, and meaningful code chunks for embedding.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # File extensions to process
        self.code_extensions = {'.cpp', '.c', '.hpp', '.h', '.cc', '.cxx'}
        
        # Patterns for code extraction
        self._init_patterns()
        
        # Processing statistics
        self.stats = {
            'files_processed': 0,
            'functions_extracted': 0,
            'classes_extracted': 0,
            'chunks_created': 0,
            'errors': 0
        }
        
        self.logger.info("PX4Processor initialized")
    
    def _init_patterns(self):
        """Initialize regex patterns for code parsing"""
        
        # Function definition patterns (C/C++)
        self.function_pattern = re.compile(
            r'^\s*(?:static\s+|inline\s+|virtual\s+|explicit\s+)?'  # Optional qualifiers
            r'(?:[a-zA-Z_][a-zA-Z0-9_]*\s*(?:<[^>]*>)?\s*)'        # Return type (including templates)  
            r'([a-zA-Z_][a-zA-Z0-9_]*)'                            # Function name (capture group 1)
            r'\s*\([^)]*\)'                                        # Parameters
            r'\s*(?:const\s*)?'                                    # Optional const
            r'\s*{',                                               # Opening brace
            re.MULTILINE
        )
        
        # Class definition patterns
        self.class_pattern = re.compile(
            r'^\s*(?:class|struct)\s+'                             # class or struct keyword
            r'([a-zA-Z_][a-zA-Z0-9_]*)'                           # Class name (capture group 1)
            r'(?:\s*:\s*[^{]*)?'                                  # Optional inheritance
            r'\s*{',                                              # Opening brace
            re.MULTILINE
        )
        
        # Include/header patterns  
        self.include_pattern = re.compile(r'^\s*#include\s*[<"][^>"]*[>"]', re.MULTILINE)
        
        # Comment patterns
        self.single_comment_pattern = re.compile(r'//.*$', re.MULTILINE)
        self.multi_comment_pattern = re.compile(r'/\*.*?\*/', re.DOTALL)
        
        # Preprocessor directives
        self.preprocessor_pattern = re.compile(r'^\s*#.*$', re.MULTILINE)
    
    def _extract_functions(self, content: str, file_path: str) -> List[Dict[str, Any]]:
        """Extract function definitions from code content"""
        functions = []
        
        try:
            for match in self.function_pattern.finditer(content):
                function_name = match.group(1)
                start_pos = match.start()
                
                # Find the full function body
                brace_count = 0
                pos = match.end() - 1  # Start at the opening brace
                end_pos = pos
                
                for i, char in enumerate(content[pos:], pos):
                    if char == '{':
                        brace_count += 1
                    elif char == '}':
                        brace_count -= 1
                        if brace_count == 0:
                            end_pos = i + 1
                            break
                
                # Extract function content
                function_content = content[start_pos:end_pos]
                
                # Calculate line numbers
                lines_before = content[:start_pos].count('\n')
                lines_in_function = function_content.count('\n')
                start_line = lines_before + 1
                end_line = start_line + lines_in_function
                
                functions.append({
                    'type': 'function',
                    'name': function_name,
                    'content': function_content,
                    'file_path': file_path,
                    'start_line': start_line,
                    'end_line': end_line,
                    'line_range': f"{start_line}-{end_line}",
                    'size_lines': lines_in_function + 1,
                    'size_chars': len(function_content)
                })
                
        except Exception as e:
            self.logger.error(f"Error extracting functions from {file_path}: {str(e)}")
            self.stats['errors'] += 1
        
        return functions
    
    def _extract_classes(self, content: str, file_path: str) -> List[Dict[str, Any]]:
        """Extract class definitions from code content"""
        classes = []
        
        try:
            for match in self.class_pattern.finditer(content):
                class_name = match.group(1)
                start_pos = match.start()
                
                # Find the full class body
                brace_count = 0
                pos = match.end() - 1  # Start at the opening brace
                end_pos = pos
                
                for i, char in enumerate(content[pos:], pos):
                    if char == '{':
                        brace_count += 1
                    elif char == '}':
                        brace_count -= 1
                        if brace_count == 0:
                            end_pos = i + 1
                            break
                
                # Extract class content
                class_content = content[start_pos:end_pos]
                
                # Calculate line numbers
                lines_before = content[:start_pos].count('\n')
                lines_in_class = class_content.count('\n')
                start_line = lines_before + 1
                end_line = start_line + lines_in_class
                
                classes.append({
                    'type': 'class',
                    'name': class_name,
                    'content': class_content,
                    'file_path': file_path,
                    'start_line': start_line,
                    'end_line': end_line,
                    'line_range': f"{start_line}-{end_line}",
                    'size_lines': lines_in_class + 1,
                    'size_chars': len(class_content)
                })
                
        except Exception as e:
            self.logger.error(f"Error extracting classes from {file_path}: {str(e)}")
            self.stats['errors'] += 1
        
        return classes
    
    def _create_file_chunks(self, content: str, file_path: str, chunk_size: int = 50) -> List[Dict[str, Any]]:
        """Create fixed-size chunks from file content as fallback"""
        chunks = []
        
        try:
            lines = content.split('\n')
            
            for i in range(0, len(lines), chunk_size):
                chunk_lines = lines[i:i + chunk_size]
                chunk_content = '\n'.join(chunk_lines)
                
                # Skip empty or whitespace-only chunks
                if not chunk_content.strip():
                    continue
                
                start_line = i + 1
                end_line = min(i + chunk_size, len(lines))
                
                chunks.append({
                    'type': 'chunk',
                    'name': f"chunk_{start_line}_{end_line}",
                    'content': chunk_content,
                    'file_path': file_path,
                    'start_line': start_line,
                    'end_line': end_line,
                    'line_range': f"{start_line}-{end_line}",
                    'size_lines': len(chunk_lines),
                    'size_chars': len(chunk_content)
                })
                
        except Exception as e:
            self.logger.error(f"Error creating chunks from {file_path}: {str(e)}")
            self.stats['errors'] += 1
        
        return chunks
    
    def process_file(self, file_path: str) -> List[Dict[str, Any]]:
        """
        Process a single source file and extract code elements.
        
        Args:
            file_path: Path to the source file
            
        Returns:
            List of extracted code elements (functions, classes, chunks)
        """
        try:
            # Check if file exists and has valid extension
            if not os.path.exists(file_path):
                self.logger.warning(f"File not found: {file_path}")
                return []
            
            file_ext = Path(file_path).suffix.lower()
            if file_ext not in self.code_extensions:
                self.logger.debug(f"Skipping file with unsupported extension: {file_path}")
                return []
            
            # Read file content
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
            except Exception as e:
                self.logger.error(f"Error reading file {file_path}: {str(e)}")
                return []
            
            # Skip empty files
            if not content.strip():
                return []
            
            code_elements = []
            
            # Extract functions
            functions = self._extract_functions(content, file_path)
            code_elements.extend(functions)
            self.stats['functions_extracted'] += len(functions)
            
            # Extract classes
            classes = self._extract_classes(content, file_path)
            code_elements.extend(classes)
            self.stats['classes_extracted'] += len(classes)
            
            # If no functions or classes found, create file chunks
            if not functions and not classes:
                chunks = self._create_file_chunks(content, file_path)
                code_elements.extend(chunks)
            
            # Add metadata to all elements
            for element in code_elements:
                element['file_name'] = os.path.basename(file_path)
                element['file_dir'] = os.path.dirname(file_path)
                element['file_ext'] = file_ext
                element['processed_at'] = self._get_current_timestamp()
                element['content_hash'] = hashlib.md5(element['content'].encode()).hexdigest()
            
            self.stats['files_processed'] += 1
            self.stats['chunks_created'] += len(code_elements)
            
            self.logger.debug(f"Processed {file_path}: {len(code_elements)} elements extracted")
            return code_elements
            
        except Exception as e:
            self.logger.error(f"Error processing file {file_path}: {str(e)}")
            self.stats['errors'] += 1
            return []
    
    def process_directory(self, directory_path: str, recursive: bool = True) -> List[Dict[str, Any]]:
        """
        Process all source files in a directory.
        
        Args:
            directory_path: Path to the directory
            recursive: Whether to process subdirectories
            
        Returns:
            List of all extracted code elements
        """
        all_elements = []
        
        try:
            if not os.path.exists(directory_path):
                self.logger.error(f"Directory not found: {directory_path}")
                return []
            
            self.logger.info(f"Processing directory: {directory_path}")
            
            # Get all source files
            pattern = "**/*" if recursive else "*"
            directory = Path(directory_path)
            
            files_to_process = []
            for extension in self.code_extensions:
                files_to_process.extend(directory.glob(f"{pattern}{extension}"))
            
            self.logger.info(f"Found {len(files_to_process)} source files to process")
            
            # Process each file
            for file_path in files_to_process:
                elements = self.process_file(str(file_path))
                all_elements.extend(elements)
                
                # Log progress periodically
                if len(all_elements) % 100 == 0:
                    self.logger.info(f"Processed {self.stats['files_processed']} files, "
                                   f"extracted {len(all_elements)} elements")
            
            self.logger.info(f"Directory processing complete: {self.stats['files_processed']} files, "
                           f"{len(all_elements)} elements extracted")
            
        except Exception as e:
            self.logger.error(f"Error processing directory {directory_path}: {str(e)}")
            self.stats['errors'] += 1
        
        return all_elements
    
    def get_processing_stats(self) -> Dict[str, Any]:
        """Get processing statistics"""
        return self.stats.copy()
    
    def reset_stats(self):
        """Reset processing statistics"""
        self.stats = {
            'files_processed': 0,
            'functions_extracted': 0,
            'classes_extracted': 0,
            'chunks_created': 0,
            'errors': 0
        }
    
    def _get_current_timestamp(self) -> str:
        """Get current timestamp as ISO string"""
        from datetime import datetime
        return datetime.now().isoformat()
    
    def filter_elements_by_size(self, elements: List[Dict[str, Any]], 
                              min_lines: int = 5, max_lines: int = 500) -> List[Dict[str, Any]]:
        """
        Filter code elements by size to get meaningful chunks.
        
        Args:
            elements: List of code elements
            min_lines: Minimum number of lines
            max_lines: Maximum number of lines
            
        Returns:
            Filtered list of elements
        """
        filtered = []
        
        for element in elements:
            size_lines = element.get('size_lines', 0)
            
            if min_lines <= size_lines <= max_lines:
                filtered.append(element)
            else:
                self.logger.debug(f"Filtered out element {element.get('name', 'unknown')} "
                                f"with {size_lines} lines")
        
        self.logger.info(f"Filtered {len(elements)} elements to {len(filtered)} "
                        f"(size range: {min_lines}-{max_lines} lines)")
        
        return filtered
    
    def get_file_summary(self, file_path: str) -> Dict[str, Any]:
        """
        Get a summary of a source file without full processing.
        
        Args:
            file_path: Path to the source file
            
        Returns:
            Dictionary with file summary information
        """
        try:
            if not os.path.exists(file_path):
                return {'error': 'File not found'}
            
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            # Basic statistics
            lines = content.split('\n')
            
            # Count different elements
            function_matches = self.function_pattern.findall(content)
            class_matches = self.class_pattern.findall(content)
            include_matches = self.include_pattern.findall(content)
            
            return {
                'file_path': file_path,
                'file_name': os.path.basename(file_path),
                'file_size_bytes': len(content),
                'total_lines': len(lines),
                'non_empty_lines': len([l for l in lines if l.strip()]),
                'function_count': len(function_matches),
                'class_count': len(class_matches),
                'include_count': len(include_matches),
                'file_extension': Path(file_path).suffix.lower(),
                'functions': function_matches,
                'classes': class_matches
            }
            
        except Exception as e:
            self.logger.error(f"Error getting file summary for {file_path}: {str(e)}")
            return {'error': str(e)}