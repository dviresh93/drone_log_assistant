#!/usr/bin/env python3
"""
Enhanced PX4 Firmware Embedding Generator
Advanced embedding generation with smart chunking, multi-model support, and rich metadata.
"""

import os
import sys
import re
import git
import hashlib
import sqlite3
import numpy as np
import lz4.frame
import pickle
from pathlib import Path
from typing import List, Dict, Tuple, Optional, Set
import argparse
import logging
from dataclasses import dataclass, asdict
from datetime import datetime
import json
from collections import defaultdict, Counter

try:
    from sentence_transformers import SentenceTransformer
    import chromadb
    from chromadb.config import Settings
    import click
    from rich.console import Console
    from rich.table import Table
    from rich.progress import Progress, track
    from rich.panel import Panel
    from rich.text import Text
except ImportError as e:
    print(f"Missing required packages. Install with:")
    print("pip install sentence-transformers chromadb numpy lz4 GitPython click rich")
    sys.exit(1)

@dataclass
class CodeChunk:
    """Represents a chunk of code with comprehensive metadata."""
    file_path: str
    content: str
    start_line: int
    end_line: int
    chunk_id: str
    file_hash: str
    language: str
    complexity: int
    functions: List[str]
    classes: List[str]
    includes: List[str]
    keywords: List[str]
    px4_module: str
    flight_stack_layer: str
    comment_ratio: float
    loc: int
    chunk_type: str  # 'function', 'class', 'header', 'config', etc.

class SmartChunker:
    """Advanced chunking with semantic boundaries."""
    
    def __init__(self):
        self.function_patterns = {
            'c': [
                r'^\s*(?:static\s+)?(?:inline\s+)?(?:\w+\s+)*\w+\s*\([^)]*\)\s*{',
                r'^\s*struct\s+\w+',
                r'^\s*enum\s+\w+',
                r'^\s*typedef\s+',
            ],
            'cpp': [
                r'^\s*(?:static\s+)?(?:inline\s+)?(?:\w+\s+)*\w+\s*\([^)]*\)\s*{',
                r'^\s*class\s+\w+',
                r'^\s*struct\s+\w+',
                r'^\s*namespace\s+\w+',
                r'^\s*template\s*<',
            ],
            'python': [
                r'^\s*def\s+\w+',
                r'^\s*class\s+\w+',
                r'^\s*async\s+def\s+\w+',
                r'^\s*@\w+',  # Decorators
            ],
            'cmake': [
                r'^\s*function\s*\(',
                r'^\s*macro\s*\(',
                r'^\s*if\s*\(',
                r'^\s*foreach\s*\(',
            ]
        }
        
        self.comment_patterns = {
            'c': [r'^\s*/\*', r'^\s*\*', r'^\s*\*/'],
            'cpp': [r'^\s*//', r'^\s*/\*', r'^\s*\*', r'^\s*\*/'],
            'python': [r'^\s*#', r'^\s*"""', r"^\s*'''"],
            'cmake': [r'^\s*#'],
        }

    def get_language(self, file_path: Path) -> str:
        """Determine programming language from file extension."""
        ext = file_path.suffix.lower()
        lang_map = {
            '.c': 'c', '.h': 'c',
            '.cpp': 'cpp', '.cc': 'cpp', '.cxx': 'cpp',
            '.hpp': 'cpp', '.hxx': 'cpp',
            '.py': 'python',
            '.cmake': 'cmake', '.txt': 'cmake',
            '.md': 'markdown', '.rst': 'markdown',
            '.yml': 'yaml', '.yaml': 'yaml',
            '.json': 'json', '.xml': 'xml',
        }
        return lang_map.get(ext, 'text')

    def is_semantic_boundary(self, line: str, patterns: List[str]) -> bool:
        """Check if line represents a semantic boundary."""
        for pattern in patterns:
            if re.match(pattern, line):
                return True
        return False

    def calculate_complexity(self, content: str) -> int:
        """Simple cyclomatic complexity calculation."""
        complexity_keywords = [
            'if', 'else', 'elif', 'while', 'for', 'switch', 'case',
            'catch', 'except', '&&', '||', '?'
        ]
        
        complexity = 1  # Base complexity
        for keyword in complexity_keywords:
            complexity += content.lower().count(keyword)
        
        return min(complexity, 50)  # Cap at 50

    def extract_functions(self, content: str, language: str) -> List[str]:
        """Extract function names from content."""
        functions = []
        patterns = {
            'c': r'^\s*(?:static\s+)?(?:inline\s+)?(?:\w+\s+)*(\w+)\s*\([^)]*\)\s*{',
            'cpp': r'^\s*(?:static\s+)?(?:inline\s+)?(?:\w+\s+)*(\w+)\s*\([^)]*\)\s*{',
            'python': r'^\s*def\s+(\w+)',
            'cmake': r'^\s*function\s*\(\s*(\w+)',
        }
        
        if language in patterns:
            for match in re.finditer(patterns[language], content, re.MULTILINE):
                functions.append(match.group(1))
        
        return functions

    def extract_classes(self, content: str, language: str) -> List[str]:
        """Extract class names from content."""
        classes = []
        patterns = {
            'cpp': r'^\s*class\s+(\w+)',
            'python': r'^\s*class\s+(\w+)',
        }
        
        if language in patterns:
            for match in re.finditer(patterns[language], content, re.MULTILINE):
                classes.append(match.group(1))
        
        return classes

    def extract_includes(self, content: str, language: str) -> List[str]:
        """Extract include/import statements."""
        includes = []
        patterns = {
            'c': r'^\s*#include\s*[<"](.*?)[>"]',
            'cpp': r'^\s*#include\s*[<"](.*?)[>"]',
            'python': r'^\s*(?:from\s+(\S+)\s+)?import\s+(.+)',
        }
        
        if language in patterns:
            for match in re.finditer(patterns[language], content, re.MULTILINE):
                if language == 'python':
                    if match.group(1):  # from X import Y
                        includes.append(f"{match.group(1)}.{match.group(2)}")
                    else:  # import X
                        includes.append(match.group(2))
                else:
                    includes.append(match.group(1))
        
        return includes

    def calculate_comment_ratio(self, content: str, language: str) -> float:
        """Calculate ratio of comment lines to total lines."""
        lines = content.splitlines()
        comment_lines = 0
        
        patterns = self.comment_patterns.get(language, [])
        
        for line in lines:
            for pattern in patterns:
                if re.match(pattern, line.strip()):
                    comment_lines += 1
                    break
        
        return comment_lines / max(len(lines), 1)

    def identify_chunk_type(self, content: str, language: str) -> str:
        """Identify the type of code chunk."""
        content_lower = content.lower()
        
        if any(keyword in content_lower for keyword in ['class ', 'struct ']):
            return 'class'
        elif any(keyword in content_lower for keyword in ['def ', 'function']):
            return 'function'
        elif any(keyword in content_lower for keyword in ['#include', 'import']):
            return 'header'
        elif any(keyword in content_lower for keyword in ['config', 'param']):
            return 'config'
        elif self.calculate_comment_ratio(content, language) > 0.7:
            return 'documentation'
        else:
            return 'code'

    def smart_chunk(self, file_path: Path, lines: List[str], full_file_path: Path = None, max_chunk_size: int = 500) -> List[CodeChunk]:
        """Create chunks respecting semantic boundaries."""
        chunks = []
        current_chunk = []
        current_start = 1
        
        language = self.get_language(file_path)
        patterns = self.function_patterns.get(language, [])
        hash_path = full_file_path if full_file_path else file_path
        file_hash = self.get_file_hash(hash_path)
        
        for i, line in enumerate(lines, 1):
            current_chunk.append(line)
            
            # Check if we've hit a semantic boundary or size limit
            if (self.is_semantic_boundary(line, patterns) and len(current_chunk) > 50) or \
               len(current_chunk) >= max_chunk_size:
                
                if current_chunk:
                    chunk = self.create_chunk(file_path, current_chunk, current_start, i, language, file_hash)
                    chunks.append(chunk)
                    current_chunk = []
                    current_start = i + 1
        
        # Handle remaining lines
        if current_chunk:
            chunk = self.create_chunk(file_path, current_chunk, current_start, len(lines), language, file_hash)
            chunks.append(chunk)
        
        return chunks

    def create_chunk(self, file_path: Path, chunk_lines: List[str], start_line: int, 
                    end_line: int, language: str, file_hash: str) -> CodeChunk:
        """Create a CodeChunk with rich metadata."""
        content = ''.join(chunk_lines).strip()
        # Use file path as provided since chunker is called with proper context
        relative_path = str(file_path)
        
        return CodeChunk(
            file_path=relative_path,
            content=content,
            start_line=start_line,
            end_line=end_line,
            chunk_id=f"{relative_path}:{start_line}-{end_line}",
            file_hash=file_hash,
            language=language,
            complexity=self.calculate_complexity(content),
            functions=self.extract_functions(content, language),
            classes=self.extract_classes(content, language),
            includes=self.extract_includes(content, language),
            keywords=self.extract_keywords(content),
            px4_module=self.identify_px4_module(relative_path),
            flight_stack_layer=self.identify_flight_stack_layer(relative_path),
            comment_ratio=self.calculate_comment_ratio(content, language),
            loc=len(content.splitlines()),
            chunk_type=self.identify_chunk_type(content, language)
        )

    def get_file_hash(self, file_path: Path) -> str:
        """Calculate SHA256 hash of file content."""
        try:
            with open(file_path, 'rb') as f:
                return hashlib.sha256(f.read()).hexdigest()
        except Exception:
            return ""

    def extract_keywords(self, content: str) -> List[str]:
        """Extract programming keywords and important terms."""
        # Common programming and PX4-specific keywords
        important_keywords = {
            'flight', 'control', 'sensor', 'mavlink', 'attitude', 'position',
            'navigation', 'mission', 'safety', 'commander', 'estimator',
            'multicopter', 'fixedwing', 'vtol', 'pwm', 'spi', 'i2c', 'uart',
            'gps', 'imu', 'magnetometer', 'barometer', 'airspeed'
        }
        
        found_keywords = []
        content_lower = content.lower()
        
        for keyword in important_keywords:
            if keyword in content_lower:
                found_keywords.append(keyword)
        
        return found_keywords

    def identify_px4_module(self, file_path: str) -> str:
        """Identify which PX4 module this code belongs to."""
        px4_modules = {
            'commander': 'Flight mode and safety management',
            'navigator': 'Mission planning and navigation',
            'attitude_estimator': 'Attitude and orientation estimation',
            'position_estimator': 'Position and velocity estimation',
            'mc_att_control': 'Multicopter attitude control',
            'mc_pos_control': 'Multicopter position control',
            'fw_att_control': 'Fixed-wing attitude control',
            'fw_pos_control': 'Fixed-wing position control',
            'vtol_att_control': 'VTOL attitude control',
            'sensors': 'Sensor drivers and calibration',
            'mavlink': 'MAVLink communication protocol',
            'ekf2': 'Extended Kalman Filter estimator',
            'land_detector': 'Landing detection',
            'flight_mode_manager': 'Flight mode management',
            'battery_status': 'Battery monitoring',
            'rc_update': 'Remote control input',
            'manual_control': 'Manual flight control',
            'offboard': 'Offboard control mode',
            'mission': 'Mission execution',
            'rtl': 'Return to launch',
            'follow_me': 'Follow me mode',
        }
        
        for module, description in px4_modules.items():
            if module in file_path.lower():
                return f"{module}: {description}"
        
        # Try to infer from path structure
        path_parts = file_path.lower().split('/')
        if 'modules' in path_parts:
            try:
                module_idx = path_parts.index('modules') + 1
                if module_idx < len(path_parts):
                    return f"{path_parts[module_idx]}: PX4 module"
            except (ValueError, IndexError):
                pass
        
        return "unknown"

    def identify_flight_stack_layer(self, file_path: str) -> str:
        """Identify which layer of the flight stack this belongs to."""
        layers = {
            'drivers': 'Hardware abstraction layer',
            'platforms': 'Platform-specific code',
            'modules': 'Application layer',
            'lib': 'Library/utility functions',
            'mavlink': 'Communication layer',
            'msg': 'Message definitions',
            'cmake': 'Build system',
            'test': 'Testing framework',
            'tools': 'Development tools',
            'integrationtests': 'Integration tests',
        }
        
        path_lower = file_path.lower()
        for layer, description in layers.items():
            if layer in path_lower:
                return f"{layer}: {description}"
        
        return "unknown"

class MultiModelEmbedder:
    """Use a single consistent model for all content types to avoid dimension issues."""
    
    def __init__(self):
        # Use a single high-quality model for all content types
        # This avoids dimension inconsistency issues with ChromaDB
        self.model = SentenceTransformer('all-MiniLM-L6-v2')  # 384 dimensions, fast and effective
        self.logger = logging.getLogger(__name__)

    def get_model(self, content_type: str) -> SentenceTransformer:
        """Get the model (same for all content types now)."""
        return self.model

    def get_content_type(self, chunk: CodeChunk) -> str:
        """Determine content type for optimal model selection."""
        # High comment ratio = natural language
        if chunk.comment_ratio > 0.7 or chunk.chunk_type == 'documentation':
            return 'comments'
        
        # Documentation files
        if chunk.file_path.endswith(('.md', '.txt', '.rst')):
            return 'docs'
        
        # Default to code model
        return 'code'

    def embed_chunk(self, chunk: CodeChunk) -> np.ndarray:
        """Generate embedding using appropriate model."""
        content_type = self.get_content_type(chunk)
        model = self.get_model(content_type)
        
        # Preprocess content
        processed_content = self.preprocess_content(chunk.content, content_type)
        
        return model.encode(processed_content)

    def preprocess_content(self, content: str, content_type: str) -> str:
        """Preprocess content for better embedding quality."""
        # Clean up content regardless of type
        lines = [line.rstrip() for line in content.splitlines() if line.strip()]
        cleaned_content = '\n'.join(lines)
        
        # Add content type prefix to help the model understand context
        if content_type == 'code':
            return f"[CODE] {cleaned_content}"
        elif content_type == 'docs':
            return f"[DOCUMENTATION] {cleaned_content}"
        elif content_type == 'comments':
            return f"[COMMENTS] {cleaned_content}"
        
        return cleaned_content

class GitAwareEmbedder:
    """Git-aware embedding updates."""
    
    def __init__(self, px4_path: str):
        self.px4_path = Path(px4_path)
        try:
            self.repo = git.Repo(px4_path)
        except git.InvalidGitRepositoryError:
            self.repo = None
            logging.warning(f"Not a git repository: {px4_path}")

    def get_changed_files_since_commit(self, commit_hash: str) -> List[Path]:
        """Get files changed since specific commit."""
        if not self.repo:
            return []
        
        changed_files = []
        try:
            # Get diff between commit and HEAD
            diff = self.repo.commit(commit_hash).diff('HEAD')
            
            for item in diff:
                if item.a_path:  # Modified file
                    file_path = self.px4_path / item.a_path
                    if file_path.exists():
                        changed_files.append(file_path)
        except Exception as e:
            logging.warning(f"Could not get git diff: {e}")
        
        return changed_files

    def get_current_commit(self) -> str:
        """Get current commit hash."""
        if not self.repo:
            return ""
        
        try:
            return self.repo.head.commit.hexsha
        except Exception:
            return ""

    def store_last_processed_commit(self, commit_hash: str, db_path: Path):
        """Store the last processed commit hash."""
        commit_file = db_path / 'last_commit.txt'
        commit_file.write_text(commit_hash)

    def get_last_processed_commit(self, db_path: Path) -> str:
        """Get the last processed commit hash."""
        commit_file = db_path / 'last_commit.txt'
        if commit_file.exists():
            return commit_file.read_text().strip()
        return ""

class EnhancedPX4EmbeddingGenerator:
    """Enhanced PX4 embedding generator with advanced features."""
    
    def __init__(self, px4_path: str, db_path: str = "./px4_embeddings"):
        self.px4_path = Path(px4_path)
        self.db_path = Path(db_path)
        self.db_path.mkdir(exist_ok=True)
        
        # Components
        self.chunker = SmartChunker()
        self.embedder = MultiModelEmbedder()
        self.git_manager = GitAwareEmbedder(str(self.px4_path))
        
        # Setup logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
        
        # Initialize ChromaDB
        self.client = chromadb.PersistentClient(path=str(self.db_path))
        self.collection = self.client.get_or_create_collection(
            name="px4_firmware",
            metadata={"description": "Enhanced PX4 firmware codebase embeddings"}
        )
        
        # File extensions to process
        self.code_extensions = {
            '.c', '.cpp', '.cc', '.cxx', '.h', '.hpp', '.hxx',
            '.py', '.cmake', '.txt', '.md', '.yml', '.yaml',
            '.json', '.xml', '.launch', '.urdf', '.sdf', '.msg'
        }
        
        # Directories to skip
        self.skip_dirs = {
            '.git', '__pycache__', 'node_modules', 'build', 
            'Build', 'builds', '.vscode', '.idea', 'logs',
            '.pytest_cache', 'htmlcov', 'coverage'
        }

    def should_process_file(self, file_path: Path) -> bool:
        """Check if file should be processed for embeddings."""
        if file_path.suffix.lower() not in self.code_extensions:
            return False
        
        # Skip if any parent directory is in skip_dirs
        for parent in file_path.parents:
            if parent.name in self.skip_dirs:
                return False
        
        # Skip very large files (>1MB)
        try:
            if file_path.stat().st_size > 1024 * 1024:
                return False
        except OSError:
            return False
                
        return True

    def get_existing_chunks(self) -> Dict[str, str]:
        """Get existing chunks and their hashes from the database."""
        try:
            results = self.collection.get(include=['metadatas'])
            existing = {}
            for metadata in results['metadatas']:
                if metadata and 'chunk_id' in metadata and 'file_hash' in metadata:
                    existing[metadata['chunk_id']] = metadata['file_hash']
            return existing
        except Exception as e:
            self.logger.warning(f"Could not get existing chunks: {e}")
            return {}

    def process_files(self, force_update: bool = False, smart_update: bool = True) -> None:
        """Process files with smart git-aware updates."""
        if not self.px4_path.exists():
            raise FileNotFoundError(f"PX4 path does not exist: {self.px4_path}")
        
        self.logger.info(f"Processing PX4 firmware at: {self.px4_path}")
        
        # Determine which files to process
        if smart_update and not force_update:
            files_to_process = self.get_files_for_smart_update()
        else:
            files_to_process = list(self.px4_path.rglob('*'))
        
        # Filter files
        files_to_process = [f for f in files_to_process if f.is_file() and self.should_process_file(f)]
        
        if not files_to_process:
            self.logger.info("No files to process")
            return
        
        self.logger.info(f"Processing {len(files_to_process)} files")
        
        # Get existing chunks to avoid reprocessing unchanged files
        existing_chunks = {} if force_update else self.get_existing_chunks()
        
        all_chunks = []
        processed_files = 0
        skipped_files = 0
        
        # Process files with progress bar
        console = Console()
        with Progress() as progress:
            task = progress.add_task("Processing files...", total=len(files_to_process))
            
            for file_path in files_to_process:
                try:
                    chunks = self.process_single_file(file_path)
                    new_chunks = []
                    
                    for chunk in chunks:
                        # Check if chunk needs updating
                        if (chunk.chunk_id in existing_chunks and 
                            existing_chunks[chunk.chunk_id] == chunk.file_hash):
                            skipped_files += 1
                            continue
                        
                        new_chunks.append(chunk)
                    
                    if new_chunks:
                        all_chunks.extend(new_chunks)
                        processed_files += 1
                    
                    progress.update(task, advance=1)
                    
                except Exception as e:
                    self.logger.warning(f"Error processing {file_path}: {e}")
                    progress.update(task, advance=1)
        
        self.logger.info(f"Found {len(all_chunks)} new/updated chunks from {processed_files} files")
        self.logger.info(f"Skipped {skipped_files} unchanged chunks")
        
        if not all_chunks:
            self.logger.info("No new chunks to process")
            return
        
        # Generate embeddings in batches
        self.generate_embeddings_batch(all_chunks)
        
        # Store current commit hash
        current_commit = self.git_manager.get_current_commit()
        if current_commit:
            self.git_manager.store_last_processed_commit(current_commit, self.db_path)
        
        self.logger.info(f"Successfully processed {len(all_chunks)} chunks")

    def get_files_for_smart_update(self) -> List[Path]:
        """Get files that need updating based on git history."""
        last_commit = self.git_manager.get_last_processed_commit(self.db_path)
        
        if not last_commit:
            # No previous processing, get all files
            return list(self.px4_path.rglob('*'))
        
        # Get changed files since last processing
        changed_files = self.git_manager.get_changed_files_since_commit(last_commit)
        
        self.logger.info(f"Smart update: {len(changed_files)} files changed since last processing")
        return changed_files

    def process_single_file(self, file_path: Path) -> List[CodeChunk]:
        """Process a single file and return chunks."""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                lines = f.readlines()
        except Exception as e:
            self.logger.warning(f"Could not read {file_path}: {e}")
            return []

        # Calculate relative path for chunker
        try:
            relative_path = file_path.relative_to(self.px4_path)
        except ValueError:
            relative_path = file_path
        
        return self.chunker.smart_chunk(relative_path, lines, file_path)

    def generate_embeddings_batch(self, chunks: List[CodeChunk]) -> None:
        """Generate embeddings for chunks in batches."""
        batch_size = 50  # Smaller batches for better memory management
        console = Console()
        
        with Progress() as progress:
            task = progress.add_task("Generating embeddings...", total=len(chunks))
            
            for i in range(0, len(chunks), batch_size):
                batch = chunks[i:i + batch_size]
                
                # Generate embeddings using appropriate models
                embeddings = []
                for chunk in batch:
                    try:
                        embedding = self.embedder.embed_chunk(chunk)
                        embeddings.append(embedding)
                        
                        # Debug: Check embedding dimensions
                        if len(embeddings) == 1:
                            self.logger.info(f"Embedding dimension: {embedding.shape}")
                            
                    except Exception as e:
                        self.logger.error(f"Error generating embedding for chunk {chunk.chunk_id}: {e}")
                        # Skip this chunk and continue
                        continue
                
                # Skip batch if no valid embeddings
                if not embeddings:
                    self.logger.warning(f"No valid embeddings in batch {i//batch_size + 1}")
                    continue
                
                # Verify all embeddings have the same dimension
                embedding_dims = [emb.shape[0] for emb in embeddings]
                if len(set(embedding_dims)) > 1:
                    self.logger.error(f"Inconsistent embedding dimensions: {set(embedding_dims)}")
                    continue
                
                # Only include chunks that have valid embeddings
                valid_chunks = batch[:len(embeddings)]
                
                # Prepare data for ChromaDB
                ids = [chunk.chunk_id for chunk in valid_chunks]
                metadatas = [self.chunk_to_metadata(chunk) for chunk in valid_chunks]
                documents = [chunk.content for chunk in valid_chunks]
                
                # Upsert to ChromaDB
                self.collection.upsert(
                    ids=ids,
                    embeddings=embeddings,
                    metadatas=metadatas,
                    documents=documents
                )
                
                progress.update(task, advance=len(batch))

    def chunk_to_metadata(self, chunk: CodeChunk) -> Dict:
        """Convert CodeChunk to metadata dictionary."""
        metadata = asdict(chunk)
        # Remove content as it's stored separately
        metadata.pop('content', None)
        
        # Convert list fields to strings (ChromaDB doesn't support lists)
        list_fields = ['functions', 'classes', 'includes', 'keywords']
        for field in list_fields:
            if field in metadata and isinstance(metadata[field], list):
                metadata[field] = ', '.join(metadata[field]) if metadata[field] else ''
        
        # Add processing timestamp
        metadata['processed_at'] = datetime.now().isoformat()
        return metadata

    def search_similar(self, query: str, n_results: int = 10, filters: Dict = None) -> List[Dict]:
        """Search for similar code chunks with optional filters."""
        where_clause = self.build_where_clause(filters or {})
        
        # Only include where clause if it's not empty
        query_params = {
            'query_texts': [query],
            'n_results': n_results,
            'include': ['documents', 'metadatas', 'distances']
        }
        
        if where_clause:
            query_params['where'] = where_clause
        
        results = self.collection.query(**query_params)
        
        similar_chunks = []
        for i in range(len(results['documents'][0])):
            similar_chunks.append({
                'content': results['documents'][0][i],
                'metadata': results['metadatas'][0][i],
                'similarity': 1 - results['distances'][0][i]
            })
        
        return similar_chunks

    def build_where_clause(self, filters: Dict) -> Dict:
        """Build ChromaDB where clause from filters."""
        where_clause = {}
        
        if 'language' in filters:
            where_clause['language'] = filters['language']
        
        if 'px4_module' in filters:
            where_clause['px4_module'] = {"$contains": filters['px4_module']}
        
        if 'chunk_type' in filters:
            where_clause['chunk_type'] = filters['chunk_type']
        
        if 'complexity_min' in filters or 'complexity_max' in filters:
            complexity_filter = {}
            if 'complexity_min' in filters:
                complexity_filter['$gte'] = filters['complexity_min']
            if 'complexity_max' in filters:
                complexity_filter['$lte'] = filters['complexity_max']
            where_clause['complexity'] = complexity_filter
        
        # Handle function name filtering (functions are stored as comma-separated strings)
        if 'function' in filters:
            where_clause['functions'] = {"$contains": filters['function']}
        
        return where_clause

    def get_comprehensive_stats(self) -> Dict:
        """Get comprehensive database statistics."""
        try:
            results = self.collection.get(include=['metadatas'])
            metadatas = results['metadatas']
            
            stats = {
                'total_chunks': len(metadatas),
                'database_path': str(self.db_path),
                'px4_path': str(self.px4_path),
            }
            
            if metadatas:
                # Language distribution
                languages = [m.get('language', 'unknown') for m in metadatas if m]
                stats['language_distribution'] = dict(Counter(languages))
                
                # Module distribution
                modules = [m.get('px4_module', 'unknown').split(':')[0] for m in metadatas if m]
                stats['module_distribution'] = dict(Counter(modules))
                
                # Complexity distribution
                complexities = [m.get('complexity', 0) for m in metadatas if m]
                stats['avg_complexity'] = sum(complexities) / len(complexities)
                stats['max_complexity'] = max(complexities)
                
                # File count
                files = set(m.get('file_path', '') for m in metadatas if m)
                stats['files_processed'] = len(files)
                
                # Database size estimation
                try:
                    db_size = sum(f.stat().st_size for f in self.db_path.rglob('*') if f.is_file())
                    stats['db_size_mb'] = db_size / (1024 * 1024)
                except:
                    stats['db_size_mb'] = 0
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Error getting stats: {e}")
            return {'error': str(e)}

# CLI Interface
@click.group()
def cli():
    """Enhanced PX4 Agent - Intelligent code search and analysis."""
    pass

@cli.command()
@click.option('--px4-path', default='./PX4_firmware', help='Path to PX4 firmware directory')
@click.option('--db-path', default='./px4_embeddings', help='Path to store embeddings database')
@click.option('--force-update', is_flag=True, help='Force update all embeddings')
@click.option('--smart-update', is_flag=True, default=True, help='Use git-aware smart updates')
def process(px4_path, db_path, force_update, smart_update):
    """Process PX4 firmware and generate embeddings."""
    generator = EnhancedPX4EmbeddingGenerator(px4_path, db_path)
    generator.process_files(force_update=force_update, smart_update=smart_update)

@cli.command()
@click.option('--query', '-q', required=True, help='Search query')
@click.option('--px4-path', default='./PX4_firmware', help='Path to PX4 firmware directory')
@click.option('--db-path', default='./px4_embeddings', help='Path to embeddings database')
@click.option('--module', '-m', help='Filter by PX4 module')
@click.option('--language', '-l', help='Filter by programming language')
@click.option('--chunk-type', '-t', help='Filter by chunk type (function, class, etc.)')
@click.option('--complexity', '-c', help='Filter by complexity range (e.g., "5-15")')
@click.option('--function', '-f', help='Filter by function name')
@click.option('--limit', '-n', default=10, help='Number of results')
def search(query, px4_path, db_path, module, language, chunk_type, complexity, function, limit):
    """Search for similar code chunks with advanced filtering."""
    generator = EnhancedPX4EmbeddingGenerator(px4_path, db_path)
    
    # Build filters
    filters = {}
    if module:
        filters['px4_module'] = module
    if language:
        filters['language'] = language
    if chunk_type:
        filters['chunk_type'] = chunk_type
    if complexity:
        try:
            min_c, max_c = map(int, complexity.split('-'))
            filters['complexity_min'] = min_c
            filters['complexity_max'] = max_c
        except ValueError:
            click.echo("Invalid complexity format. Use 'min-max' (e.g., '5-15')")
            return
    if function:
        filters['function'] = function
    
    # Search
    results = generator.search_similar(query, limit, filters)
    
    # Display results
    console = Console()
    
    if not results:
        console.print("No results found.", style="yellow")
        return
    
    console.print(f"\n🔍 Top {len(results)} results for: '{query}'", style="bold blue")
    console.print("=" * 80, style="dim")
    
    for i, result in enumerate(results, 1):
        metadata = result['metadata']
        
        # Create result panel
        title = f"{i}. {metadata.get('file_path', 'unknown')}"
        subtitle = f"Lines {metadata.get('start_line', 0)}-{metadata.get('end_line', 0)} | " \
                  f"Similarity: {result['similarity']:.3f} | " \
                  f"Language: {metadata.get('language', 'unknown')} | " \
                  f"Complexity: {metadata.get('complexity', 0)}"
        
        content_preview = result['content'][:300] + "..." if len(result['content']) > 300 else result['content']
        
        panel_content = f"[dim]{subtitle}[/dim]\n\n{content_preview}"
        
        if metadata.get('px4_module') and metadata['px4_module'] != 'unknown':
            panel_content += f"\n\n[cyan]Module: {metadata['px4_module']}[/cyan]"
        
        if metadata.get('functions') and metadata['functions'].strip():
            functions_list = metadata['functions'].split(', ')[:3]  # Show first 3 functions
            panel_content += f"\n[green]Functions: {', '.join(functions_list)}[/green]"
        
        console.print(Panel(panel_content, title=title, expand=False))
        console.print()

@cli.command()
@click.option('--px4-path', default='./PX4_firmware', help='Path to PX4 firmware directory')
@click.option('--db-path', default='./px4_embeddings', help='Path to embeddings database')
def stats(px4_path, db_path):
    """Show comprehensive database statistics and analytics."""
    generator = EnhancedPX4EmbeddingGenerator(px4_path, db_path)
    stats_data = generator.get_comprehensive_stats()
    
    console = Console()
    
    # Main stats
    console.print(Panel.fit("📊 PX4 Embedding Database Statistics", style="bold blue"))
    
    main_table = Table(show_header=False, box=None)
    main_table.add_column("Metric", style="cyan")
    main_table.add_column("Value", style="white")
    
    main_table.add_row("Total Chunks", f"{stats_data.get('total_chunks', 0):,}")
    main_table.add_row("Files Processed", f"{stats_data.get('files_processed', 0):,}")
    main_table.add_row("Database Size", f"{stats_data.get('db_size_mb', 0):.1f} MB")
    main_table.add_row("Average Complexity", f"{stats_data.get('avg_complexity', 0):.1f}")
    main_table.add_row("Max Complexity", f"{stats_data.get('max_complexity', 0)}")
    main_table.add_row("PX4 Path", str(stats_data.get('px4_path', 'unknown')))
    main_table.add_row("Database Path", str(stats_data.get('database_path', 'unknown')))
    
    console.print(main_table)
    console.print()
    
    # Language distribution
    if 'language_distribution' in stats_data:
        lang_table = Table(title="📝 Language Distribution", show_header=True)
        lang_table.add_column("Language", style="cyan")
        lang_table.add_column("Chunks", justify="right", style="white")
        lang_table.add_column("Percentage", justify="right", style="green")
        
        total_chunks = stats_data['total_chunks']
        for lang, count in sorted(stats_data['language_distribution'].items(), 
                                key=lambda x: x[1], reverse=True):
            percentage = (count / total_chunks) * 100 if total_chunks > 0 else 0
            lang_table.add_row(lang.title(), f"{count:,}", f"{percentage:.1f}%")
        
        console.print(lang_table)
        console.print()
    
    # Module distribution (top 10)
    if 'module_distribution' in stats_data:
        module_table = Table(title="🚁 Top PX4 Modules", show_header=True)
        module_table.add_column("Module", style="cyan")
        module_table.add_column("Chunks", justify="right", style="white")
        module_table.add_column("Percentage", justify="right", style="green")
        
        total_chunks = stats_data['total_chunks']
        top_modules = sorted(stats_data['module_distribution'].items(), 
                           key=lambda x: x[1], reverse=True)[:10]
        
        for module, count in top_modules:
            percentage = (count / total_chunks) * 100 if total_chunks > 0 else 0
            module_table.add_row(module.title(), f"{count:,}", f"{percentage:.1f}%")
        
        console.print(module_table)

def main():
    """Main entry point supporting both CLI and direct calls."""
    if len(sys.argv) == 1:
        # No arguments, run default processing
        generator = EnhancedPX4EmbeddingGenerator('./PX4_firmware', './px4_embeddings')
        generator.process_files()
    else:
        # Use CLI
        cli()

if __name__ == '__main__':
    main() 