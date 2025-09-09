from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, wait
from flask import Flask, request, jsonify, Response, send_file

import threading  
import time
import yaml
import logging
import os
import glob
import re
import subprocess
import asyncio

from pyulog import ULog

from utils.loadConfig import LoadConfig
from utils.get_vehicle_motion_state_ts import GetVehicleMotionStateTS
from utils.process_log_review_results import ProcessLogReviewResult
from utils.log_validator import LogValidator
from utils.result_formatter import ResultFormatter
from utils.module_processor import ModuleProcessor

from modules.health_check.sensor_status import SensorStatus
from modules.health_check.battery_status import BatteryStatus
from modules.health_check.manual_control_setpoints import ManualControlSetpoint
from modules.health_check.check_firmware_status import FirmwareInfo
from modules.health_check.actuator_status import ActuatorStatus
from modules.health_check.parse_logged_messages import LoggedMessages
from modules.health_check.gps_status import GpsStatus
from modules.health_check.cpuload_status import CpuLoadStatus
from modules.health_check.log_ulg_results import LogUlgParsingResults
from modules.health_check.param_diff import ParamDiff
from modules.health_check.pos_vel_alt_estimate_status import PosVelAltEstimateStatus
from modules.health_check.ekf_innovations_status import EKFInnovationsStatus
from modules.flight_analysis.vehicle_motion_analysis import VehicleMotionAnalysis
from modules.flight_analysis.vehicle_mag_analysis import VehicleMagAnalysis

from .base_module_class import BaseLogParserModule

logger = logging.getLogger(__name__)

class ProcessUlogCallback(threading.Thread):
    def __init__(self, ulog_file_path=None, ulog_file_object=None, ulog_filename=None, processing_mode=None, ulog_files=None):
        threading.Thread.__init__(self)
        self.ulog_file_path = ulog_file_path
        self.ulog_file_object = ulog_file_object
        self.ulog_filename = ulog_filename
        self.processing_mode = processing_mode
        self.ulog_files = ulog_files
        self.ulog_config = None
        self.ulg_err = [] 
        self.processed_results_list = []
        self.mutex_lock = threading.Lock()
        self.batch_processing_objects_list = []
        
        # Define the desired display order
        self.display_order = [
            "disp_check_firmware_status_instance",
            "disp_logged_messages_instance",
            "disp_param_diff_instance",
            "disp_posvelalt_estimate_instance",
            "disp_ekf_innovations_instance",
            "disp_sensor_status_instance",
            "disp_gps_status_instance",
            "disp_battery_status_instance",
            "disp_actuator_status_instance",
            "disp_manual_control_setpoints_instance",
            "disp_cpu_load_instance",
        ]
        
        self.init_fw_db = self._init_fw_db()
        
        # Initialize helper classes
        self.display_key_map = self._load_firmware_db()
        self.log_validator = LogValidator(LoadConfig)
        self.result_formatter = ResultFormatter(self.display_key_map, self.display_order)
        self.module_processor = ModuleProcessor(self._update_results)
        
        # OPTIMIZATION: Add result caching system
        self._init_result_cache()

    def _init_result_cache(self):
        """Initialize the result caching system"""
        import hashlib
        import json
        import pickle
        
        self.cache_dir = os.path.join(os.path.dirname(__file__), "..", "cache")
        os.makedirs(self.cache_dir, exist_ok=True)
        
        # Cache settings
        self.cache_ttl = 86400  # 24 hours
        self.cache_enabled = True
        
        logger.info(f"[CACHE] Result cache initialized at: {self.cache_dir}")
    
    def _generate_file_hash(self, file_path: str) -> str:
        """Generate a hash for a file to use as cache key"""
        try:
            import hashlib
            hasher = hashlib.md5()
            
            # Include file path and modification time
            hasher.update(file_path.encode())
            if os.path.exists(file_path):
                mtime = os.path.getmtime(file_path)
                hasher.update(str(mtime).encode())
            
            return hasher.hexdigest()
        except Exception as e:
            logger.warning(f"[CACHE] Error generating file hash: {e}")
            return f"fallback_{int(time.time())}"
    
    def _get_cached_results(self, file_path: str) -> tuple:
        """Get cached results if available and not expired"""
        if not self.cache_enabled:
            return None, None
            
        try:
            file_hash = self._generate_file_hash(file_path)
            cache_file = os.path.join(self.cache_dir, f"{file_hash}.cache")
            
            if not os.path.exists(cache_file):
                return None, None
            
            # Check if cache is expired
            cache_age = time.time() - os.path.getmtime(cache_file)
            if cache_age > self.cache_ttl:
                logger.info(f"[CACHE] Cache expired for {os.path.basename(file_path)} (age: {cache_age:.0f}s)")
                os.remove(cache_file)
                return None, None
            
            # Load cached results
            import pickle
            with open(cache_file, 'rb') as f:
                cached_data = pickle.load(f)
            
            logger.info(f"[CACHE HIT] Using cached results for {os.path.basename(file_path)} (age: {cache_age:.0f}s)")
            return cached_data.get('processed_results'), cached_data.get('base_log_parser_module')
            
        except Exception as e:
            logger.warning(f"[CACHE] Error loading cached results: {e}")
            return None, None
    
    def _store_cached_results(self, file_path: str, processed_results, base_log_parser_module):
        """Store processing results in cache"""
        if not self.cache_enabled:
            return
            
        try:
            file_hash = self._generate_file_hash(file_path)
            cache_file = os.path.join(self.cache_dir, f"{file_hash}.cache")
            
            # Prepare data for caching
            cache_data = {
                'processed_results': processed_results,
                'base_log_parser_module': base_log_parser_module,
                'cached_at': time.time(),
                'file_path': file_path
            }
            
            # Store in cache
            import pickle
            with open(cache_file, 'wb') as f:
                pickle.dump(cache_data, f)
            
            logger.info(f"[CACHE STORE] Cached results for {os.path.basename(file_path)}")
            
        except Exception as e:
            logger.warning(f"[CACHE] Error storing cached results: {e}")

    # Initialization and Setup Methods
    def _init_fw_db(self):
        """Initialize the firmware database by scanning prod_logs and updating fw_db.yaml and drone thresholds"""
        try:
            # Fixed paths (no 'backend/' prefix since we're already in backend directory)
            prod_logs_dir = "config/prod_logs"
            fw_db_path = "config/ulg_app_thr/fw_db.yaml"
            threshold_dir = "config/drone_thresholds"
            
            logger.info("=" * 60)
            logger.info("STARTING FIRMWARE DATABASE INITIALIZATION")
            logger.info("=" * 60)
            logger.info(f"Production logs directory: {prod_logs_dir}")
            logger.info(f"Firmware DB path: {fw_db_path}")
            logger.info(f"Threshold directory: {threshold_dir}")
            
            # 1. List all .ulg files in prod_logs
            logger.info(f"Scanning for .ulg files in {prod_logs_dir}...")
            ulg_files = glob.glob(os.path.join(prod_logs_dir, "*.ulg"))
            
            if not ulg_files:
                logger.warning(f"No .ulg files found in {prod_logs_dir}")
                return True
            
            logger.info(f"Found {len(ulg_files)} .ulg files:")
            for i, file in enumerate(ulg_files, 1):
                logger.info(f"  {i}. {os.path.basename(file)}")
            
            # 2. Load current fw_db.yaml
            logger.info(f"\nLoading existing firmware database from {fw_db_path}...")
            fw_db = {}
            existing_entries_count = 0
            
            if os.path.exists(fw_db_path):
                logger.info(f"Found existing fw_db.yaml, parsing current entries...")
                with open(fw_db_path, 'r') as f:
                    content = f.read()
                    
                # Parse the current format which is SHA: [drone, version]
                current_entries = {}
                for line_num, line in enumerate(content.split('\n'), 1):
                    line = line.strip()
                    if ':' in line and '[' in line and ']' in line and not line.startswith('#'):
                        try:
                            sha, drone_fw = line.split(':', 1)
                            sha = sha.strip()
                            drone_fw = drone_fw.strip()
                            
                            # Parse [drone, version] format
                            if drone_fw.startswith('[') and drone_fw.endswith(']'):
                                parts = drone_fw[1:-1].split(',')
                                if len(parts) == 2:
                                    drone = parts[0].strip()
                                    fw_version = parts[1].strip()
                                    current_entries[sha] = [drone, fw_version]
                                    existing_entries_count += 1
                                    logger.debug(f"  Parsed line {line_num}: {sha} -> [{drone}, {fw_version}]")
                        except Exception as e:
                            logger.warning(f"  Failed to parse line {line_num}: '{line}' - {e}")
                            continue
                            
                fw_db = current_entries
                logger.info(f"Loaded {existing_entries_count} existing entries from fw_db.yaml")
            else:
                logger.info("No existing fw_db.yaml found, will create new one")
            
            # Track what we need to update
            updated_fw_db = False
            new_entries = 0
            updated_entries = 0
            skipped_entries = 0
            error_entries = 0
            drone_versions = {}  # Track versions per drone for threshold updates
            
            logger.info(f"\nProcessing {len(ulg_files)} .ulg files...")
            logger.info("-" * 50)
            
            for file_num, ulg_file in enumerate(ulg_files, 1):
                filename = os.path.basename(ulg_file)
                logger.info(f"\nProcessing file {file_num}/{len(ulg_files)}: {filename}")
                
                # 3. Parse drone name and fw version from filename
                logger.debug(f"  Parsing filename pattern...")
                match = re.match(r"([a-zA-Z0-9]+)-([vV][\d\.]+(?:-[a-zA-Z]+)?)-ffprod\.ulg", filename)
                
                if not match:
                    logger.error(f"  ❌ Filename doesn't match expected pattern: <drone>-<fw_version>-ffprod.ulg")
                    error_entries += 1
                    continue
                    
                drone = match.group(1)
                fw_version = match.group(2)
                logger.info(f"  ✅ Parsed: drone='{drone}', fw_version='{fw_version}'")
                
                # 4. Get git SHA from ULog file using pyulog (same as LoadConfig does)
                logger.debug(f"  Reading ULog file to extract git SHA...")
                try:
                    with open(ulg_file, 'rb') as f:
                        ulog = ULog(f)
                        sha = ulog.msg_info_dict.get("ver_sw")
                        
                        if not sha:
                            logger.error(f"  ❌ No git SHA found in ULog file {ulg_file}")
                            error_entries += 1
                            continue
                        
                        logger.info(f"  ✅ Git SHA from ULog: {sha}")
                        
                except Exception as e:
                    logger.error(f"  ❌ Error reading ULog file {ulg_file}: {e}")
                    error_entries += 1
                    continue
                
                # 5. Update fw_db if this SHA+drone+version combination is new or different
                logger.debug(f"  Checking if fw_db needs update...")
                if sha not in fw_db:
                    fw_db[sha] = [drone, fw_version]
                    updated_fw_db = True
                    new_entries += 1
                    logger.info(f"  ✅ NEW ENTRY: {sha} -> [{drone}, {fw_version}]")
                elif fw_db[sha] != [drone, fw_version]:
                    old_entry = fw_db[sha]
                    fw_db[sha] = [drone, fw_version]
                    updated_fw_db = True
                    updated_entries += 1
                    logger.info(f"  ✅ UPDATED: {sha} -> [{drone}, {fw_version}] (was [{old_entry[0]}, {old_entry[1]}])")
                else:
                    skipped_entries += 1
                    logger.debug(f"  ⏭️  UNCHANGED: {sha} -> [{drone}, {fw_version}]")
                
                # Track versions for each drone
                if drone not in drone_versions:
                    drone_versions[drone] = set()
                drone_versions[drone].add(fw_version)
                logger.debug(f"  Added {fw_version} to {drone} version set")
            
            # Summary of processing
            logger.info("\n" + "=" * 50)
            logger.info("FILE PROCESSING SUMMARY")
            logger.info("=" * 50)
            logger.info(f"Total files processed: {len(ulg_files)}")
            logger.info(f"New entries added: {new_entries}")
            logger.info(f"Existing entries updated: {updated_entries}")
            logger.info(f"Unchanged entries: {skipped_entries}")
            logger.info(f"Files with errors: {error_entries}")
            logger.info(f"Total fw_db entries: {len(fw_db)}")
            
            # 6. Save updated fw_db.yaml if changes were made
            if updated_fw_db:
                logger.info(f"\nSaving updated fw_db.yaml...")
                self._save_fw_db(fw_db_path, fw_db)
                logger.info(f"✅ Successfully updated {fw_db_path}")
            else:
                logger.info(f"\n⏭️  No changes needed for fw_db.yaml")
            
            # 7. Update drone threshold files
            logger.info(f"\nUpdating drone threshold files...")
            logger.info("-" * 40)
            
            threshold_updates = 0
            for drone, versions in drone_versions.items():
                threshold_path = os.path.join(threshold_dir, f"{drone}.yaml")
                logger.info(f"\nProcessing {drone} threshold file...")
                logger.info(f"  Threshold file: {threshold_path}")
                logger.info(f"  Versions found: {sorted(list(versions))}")
                
                if os.path.exists(threshold_path):
                    if self._update_drone_threshold(threshold_path, drone, sorted(list(versions))):
                        threshold_updates += 1
                        logger.info(f"  ✅ Updated {drone} threshold file")
                    else:
                        logger.info(f"  ⏭️  No changes needed for {drone} threshold file")
                else:
                    logger.error(f"  ❌ Threshold file not found: {threshold_path}")
            
            # Final summary
            logger.info("\n" + "=" * 60)
            logger.info("FIRMWARE DATABASE INITIALIZATION COMPLETE")
            logger.info("=" * 60)
            logger.info(f"✅ Processed {len(ulg_files)} files")
            logger.info(f"✅ fw_db.yaml: {new_entries} new + {updated_entries} updated entries")
            logger.info(f"✅ Threshold files: {threshold_updates} updated")
            if error_entries > 0:
                logger.warning(f"⚠️  {error_entries} files had errors")
            logger.info("=" * 60)
            
            return True
            
        except Exception as e:
            logger.error("=" * 60)
            logger.error("CRITICAL ERROR IN FIRMWARE DATABASE INITIALIZATION")
            logger.error("=" * 60)
            logger.error(f"Error: {e}", exc_info=True)
            logger.error("=" * 60)
            return False

    def _save_fw_db(self, fw_db_path, fw_db):
        """Save the firmware database in the expected format"""
        try:
            logger.debug(f"Saving fw_db with {len(fw_db)} entries...")
            
            with open(fw_db_path, 'w') as f:
                f.write("# get_fw_ver: \n")
                f.write("# git sha: [drone, fw_version] \n")
                
                # Group by drone for better organization
                drone_groups = {}
                for sha, (drone, fw_version) in fw_db.items():
                    if drone not in drone_groups:
                        drone_groups[drone] = []
                    drone_groups[drone].append((sha, fw_version))
                
                logger.debug(f"Organized entries into {len(drone_groups)} drone groups:")
                for drone, entries in sorted(drone_groups.items()):
                    logger.debug(f"  {drone}: {len(entries)} entries")
                    f.write(f"# {drone} \n")
                    for sha, fw_version in sorted(entries, key=lambda x: x[1]):  # Sort by version
                        f.write(f"{sha}: [{drone}, {fw_version}]\n")
                        logger.debug(f"    Wrote: {sha}: [{drone}, {fw_version}]")
                
                # Add the existing comments about sysautostart values
                f.write("\n# sysautostart value corresponding to drone type\n")
                f.write("# get_drone_type:\n")
                f.write("# 1002003: astro-black\n")
                f.write("# 1002004: astro-blue\n")
                f.write("# 4510: alta-black\n")
                f.write("# 4511: alta-blue\n")
                f.write("# 1002003_astro\n")
                f.write("# 1002004_astro_blue\n")
                f.write("# 1002013_astro_max\n")
                f.write("# 1002014_astro_max_blue\n")
            
            logger.debug(f"Successfully wrote fw_db.yaml")
            
        except Exception as e:
            logger.error(f"Failed to save fw_db.yaml: {e}", exc_info=True)
            raise

    def _update_drone_threshold(self, threshold_path, drone, versions):
        """Update the drone threshold file with new firmware versions"""
        try:
            logger.debug(f"Reading threshold file: {threshold_path}")
            
            # Read current threshold file
            with open(threshold_path, 'r') as f:
                content = f.read()
            
            # Find the fw_version line and update it
            lines = content.split('\n')
            updated = False
            old_fw_line = None
            
            for i, line in enumerate(lines):
                if line.strip().startswith('fw_version:') and '&fw_version' in line:
                    old_fw_line = line
                    # Create new fw_version line
                    versions_str = '", "'.join(versions)
                    new_line = f'fw_version: &fw_version ["{versions_str}"]'
                    
                    logger.debug(f"  Current line: {line}")
                    logger.debug(f"  New line: {new_line}")
                    
                    if lines[i] != new_line:
                        lines[i] = new_line
                        updated = True
                        logger.info(f"  Updated {drone} fw_version line")
                        logger.debug(f"    Old: {old_fw_line}")
                        logger.debug(f"    New: {new_line}")
                    else:
                        logger.debug(f"  fw_version line already up to date")
                    break
            else:
                logger.warning(f"  Could not find fw_version line in {threshold_path}")
                return False
            
            # Save if updated
            if updated:
                logger.debug(f"Writing updated threshold file...")
                with open(threshold_path, 'w') as f:
                    f.write('\n'.join(lines))
                logger.debug(f"Successfully updated {threshold_path}")
                return True
            else:
                logger.debug(f"No updates needed for {threshold_path}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to update threshold file {threshold_path}: {e}", exc_info=True)
            return False

    def _load_firmware_db(self):
        file_location = f"config/ulg_app_thr/display_key_map.yaml"
        with open(file_location, 'r') as file:
            return yaml.safe_load(file)

    def _initialize_baseclass_module(self, customer_log_file):
        """Initialize and validate a log parser module"""
        base_log_parser_module = BaseLogParserModule()
        
        # Handle file paths (strings) from saved files
        filename = os.path.basename(customer_log_file)
        base_log_parser_module.ulog_filename = filename[:-4]
        
        # Create a simple object with the required attributes
        class FileInfo:
            def __init__(self, filepath):
                self.filename = os.path.basename(filepath)
                self.filepath = filepath
                self.stream = open(filepath, 'rb')
            
            def __del__(self):
                if hasattr(self, 'stream') and self.stream:
                    self.stream.close()
        
        base_log_parser_module.customer_log_file = FileInfo(customer_log_file)
        
        base_log_parser_module.processing_mode = self.processing_mode

        # Validate the ULog file
        base_log_parser_module = self.log_validator.validate_ulog(base_log_parser_module)
        
        # If valid, continue with additional checks
        if not base_log_parser_module.ulg_err["Invalid FW"]: 
            base_log_parser_module = self._check_is_blue_variant(base_log_parser_module)
            base_log_parser_module = self._check_is_pos_data_available(base_log_parser_module)
            base_log_parser_module = self._validate_required_topics(base_log_parser_module)
            base_log_parser_module = self.log_validator.validate_ulg_topics(base_log_parser_module)
            base_log_parser_module.ulog_dict = self._ulog_to_dict(base_log_parser_module)
        
        # Process vehicle motion state if applicable
        if not base_log_parser_module.ulg_err.get("Req ulg topics not present") and base_log_parser_module.pos_data_available: 
            base_log_parser_module = self._update_and_validate_vehicle_motion_state(base_log_parser_module)

        return base_log_parser_module

    def _process_ulg_and_get_result(self):
        """Main processing workflow for ULog files"""
        try:
            print(f"\n=== Number of logs to process # {len(self.ulog_files)} files ===\n")
            is_single_file = len(self.ulog_files) == 1
            batch_ulg_err_dict_list = []

            # Process each file
            for customer_log_file in self.ulog_files:
                try:
                    # Handle both file paths (strings) and FileStorage objects
                    filename = getattr(customer_log_file, 'filename', customer_log_file) if hasattr(customer_log_file, 'filename') else os.path.basename(customer_log_file)
                    print(f"\n>>> Processing file: {filename} <<<\n")
                    
                    # Initialize and validate
                    base_log_parser_module = self._initialize_baseclass_module(customer_log_file)
                    
                    # Check for validation errors and handle them
                    error_result = self._check_and_handle_validation_errors(
                        base_log_parser_module, 
                        customer_log_file, 
                        is_single_file, 
                        batch_ulg_err_dict_list
                    )
                    
                    if error_result:
                        if is_single_file:
                            return error_result, base_log_parser_module
                        continue  # Skip to next file in batch mode
                    
                    # Process valid file
                    base_log_parser_module = self._process_ulog_and_get_results(base_log_parser_module)
                    self.batch_processing_objects_list.append(base_log_parser_module)

                except Exception as file_error:
                    # Log the error for this specific file
                    filename = getattr(customer_log_file, 'filename', customer_log_file) if hasattr(customer_log_file, 'filename') else os.path.basename(customer_log_file)
                    error_msg = f"Error processing file {filename}: {str(file_error)}"
                    logger.error(error_msg, exc_info=True)
                    
                    # Try to extract param diff even if processing failed
                    # We need to attempt initialization to get the base_log_parser_module
                    try:
                        filename = getattr(customer_log_file, 'filename', customer_log_file) if hasattr(customer_log_file, 'filename') else os.path.basename(customer_log_file)
                        print(f"\n>>> Processing failed, attempting parameter diff extraction for {filename} <<<")
                        temp_base_log_parser_module = self._initialize_baseclass_module(customer_log_file)
                        self._extract_param_diff_if_possible(temp_base_log_parser_module)
                    except Exception as param_error:
                        print(f">>> Could not extract parameter diff: {str(param_error)} <<<")
                    
                    # Create error info for this file
                    error_info = {
                        "filename": getattr(customer_log_file, 'filename', customer_log_file) if hasattr(customer_log_file, 'filename') else os.path.basename(customer_log_file),
                        "errors": {"Processing Error": error_msg}
                    }
                    batch_ulg_err_dict_list.append(error_info)
                    
                    # For single file mode, return the error immediately
                    if is_single_file:
                        self._log_ulg_parsing_results()
                        formatted_error = self.result_formatter.format_error_for_display(error_info)
                        return [formatted_error]
                    
                    # For batch mode, continue with next file
                    continue

            # After processing all files
            self._log_ulg_parsing_results()
            
            # Format and return results
            return self.result_formatter.format_and_return_results(
                is_single_file, 
                batch_ulg_err_dict_list, 
                self.processed_results_list,
                base_log_parser_module
            )

        except Exception as e:
            # Catch any unexpected errors in the overall process
            error_msg = f"Critical error in log processing: {str(e)}"
            logger.error(error_msg, exc_info=True)
            raise

    def _extract_param_diff_if_possible(self, base_log_parser_module):
        """Extract parameter diff even if validation failed, as long as we have parameters"""
        try:
            # Check if we have the basic requirements for param diff
            if (hasattr(base_log_parser_module, 'ulog_config') and 
                base_log_parser_module.ulog_config and 
                hasattr(base_log_parser_module.ulog_config, 'params_from_ulog') and
                base_log_parser_module.ulog_config.params_from_ulog and
                hasattr(base_log_parser_module.ulog_config, 'drone_type') and
                hasattr(base_log_parser_module.ulog_config, 'fw_version') and
                base_log_parser_module.ulog_config.drone_type and
                base_log_parser_module.ulog_config.fw_version):
                
                print(f"\n>>> Extracting parameter diff for failed validation (drone: {base_log_parser_module.ulog_config.drone_type}, fw: {base_log_parser_module.ulog_config.fw_version}) <<<")
                
                # Import ParamDiff here to avoid circular imports
                from modules.health_check.param_diff import ParamDiff
                from utils.process_log_review_results import ProcessLogReviewResult
                
                # Initialize process_log_review_result if not present
                if not hasattr(base_log_parser_module, 'process_log_review_result'):
                    base_log_parser_module.process_log_review_result = ProcessLogReviewResult(
                        ulog_config=base_log_parser_module.ulog_config
                    )
                
                # Create param diff instance and process
                param_diff_instance = ParamDiff(base_log_parser_module)
                param_diff_result = param_diff_instance.process_data()
                
                # Add to results
                display_key = "disp_param_diff_instance"
                result = {
                    "key": self.display_key_map.get(display_key),
                    "value": param_diff_result
                }
                
                with self.mutex_lock:
                    self.processed_results_list.append(result)
                
                print(f">>> Successfully extracted parameter diff despite validation failure <<<")
                return True
                
        except Exception as e:
            print(f">>> Failed to extract parameter diff: {str(e)} <<<")
            logger.debug(f"Parameter diff extraction failed: {str(e)}", exc_info=True)
            
        return False

    def _check_and_handle_validation_errors(self, base_log_parser_module, customer_log_file, is_single_file, batch_ulg_err_dict_list):
        """Handle validation errors from the log validation process"""
        
        # Check for Invalid Firmware errors
        if base_log_parser_module.ulg_err["Invalid FW"]:
            print("\nDEBUG: Validation failed, logging error (Invalid FW)")
            # Try to extract parameter diff for failed validation
            self._extract_param_diff_if_possible(base_log_parser_module)
            self.batch_processing_objects_list.append(base_log_parser_module)
            error_info = {
                "filename": getattr(customer_log_file, 'filename', customer_log_file) if hasattr(customer_log_file, 'filename') else os.path.basename(customer_log_file),
                "errors": base_log_parser_module.ulg_err
            }
            batch_ulg_err_dict_list.append(error_info)
            
            if is_single_file:
                self._log_ulg_parsing_results()
                formatted_error = self.result_formatter.format_error_for_display(error_info)
                return [formatted_error]
            return True  # Signal to continue for batch mode
        
        # Check for missing required topics
        if base_log_parser_module.ulg_err.get("Req ulg topics not present"):
            print("\nDEBUG: Validation failed, logging error (Missing topics)")
            # Try to extract parameter diff for failed validation
            self._extract_param_diff_if_possible(base_log_parser_module)
            self.batch_processing_objects_list.append(base_log_parser_module)
            error_info = {
                "filename": getattr(customer_log_file, 'filename', customer_log_file) if hasattr(customer_log_file, 'filename') else os.path.basename(customer_log_file),
                "errors": base_log_parser_module.ulg_err
            }
            batch_ulg_err_dict_list.append(error_info)
            
            if is_single_file:
                self._log_ulg_parsing_results()
                formatted_error = self.result_formatter.format_error_for_display(error_info)
                return [formatted_error]
            return True  # Signal to continue for batch mode

    def _update_results(self, instance_name, instance_result): 
        """Update the results list with processed data from a module"""
        display_key = "disp_" + str(instance_name)
        result = {
            "key": self.display_key_map.get(display_key),
            "value": instance_result.process_data()
        }
        
        with self.mutex_lock:
            self.processed_results_list.append(result)

    def _process_ulog_and_get_results(self, base_log_parser_module):
        """Process a ULog file through all the health check modules"""
        try:
            logger.debug("Starting module processing...")
            
            # Initialize process_log_review_result first
            base_log_parser_module.process_log_review_result = ProcessLogReviewResult(
                ulog_config=base_log_parser_module.ulog_config
            )
            
            # Process health check modules
            self.module_processor.process_health_check_modules(
                base_log_parser_module, 
                self.processing_mode
            )
            
            # Process analysis modules
            self.module_processor.process_analysis_modules(base_log_parser_module)
            
            # Integrate with session data manager for log expert
            self._integrate_with_session_data_manager(base_log_parser_module)
            
            logger.debug("Log processing complete!")
            return base_log_parser_module
            
        except Exception as e:
            logger.error(f"Critical error during processing: {str(e)}", exc_info=True)
            raise
    
    def _integrate_with_session_data_manager(self, base_log_parser_module):
        """Integrate processed module with session data manager for log expert"""
        try:
            # Import session data manager
            from .session_data_manager import session_data_manager
            
            # Generate session ID from filename
            session_id = f"session_{base_log_parser_module.ulog_filename}_{int(time.time())}"
            
            # Store and embed the module asynchronously
            asyncio.create_task(
                session_data_manager.store_processed_module(session_id, base_log_parser_module)
            )
            
            logger.info(f"[ULOG_PROCESSING] Integrated module with session data manager: {session_id}")
            
        except Exception as e:
            logger.warning(f"[ULOG_PROCESSING] Failed to integrate with session data manager: {e}")
            # Don't fail the main processing if session integration fails

    # Utility methods
    def _log_ulg_parsing_results(self):
        """Log parsing results to file"""
        log_ulg_parsing_results = LogUlgParsingResults()
        log_ulg_parsing_results.log_data_to_txt(self.batch_processing_objects_list)

    def _check_is_pos_data_available(self, base_log_parser_module): 
        """Check if position data is available in the log"""
        base_log_parser_module.pos_data_available = not (
            base_log_parser_module.ulog_config.drone_type == "astro" and \
                base_log_parser_module.ulog_config.params_from_ulog["SDLOG_NO_POS_DAT"] == 1
        )
        return base_log_parser_module
    
    def _check_is_blue_variant(self, base_log_parser_module): 
        """Check if this is a blue variant drone"""
        req_blue_autostart_values = base_log_parser_module.ulog_config.get_threshold("blue_autostart_values")
        drone_autostart_value = base_log_parser_module.ulog_config.params_from_ulog["SYS_AUTOSTART"]
        base_log_parser_module.is_blue = (drone_autostart_value in req_blue_autostart_values) 
        return base_log_parser_module

    def _update_base_class_with_vehicle_motion_ts(self, base_log_parser_module):
        """Update the base class with vehicle motion timestamps"""
        try:
            if (base_log_parser_module.ulog_config.drone_type == "astro" and not base_log_parser_module.pos_data_available):
                return base_log_parser_module
            
            # Check if required topics exist
            required_topics = ['vehicle_local_position', 'vehicle_land_detected', 'manual_control_setpoint']
            missing_topics = []
            
            for topic in required_topics:
                if topic not in base_log_parser_module.ulog_dict:
                    missing_topics.append(topic)
            
            if missing_topics:
                error_msg = f"Required position topics missing: {', '.join(missing_topics)}"
                logger.error(error_msg)
                
                # Add error to base_log_parser_module
                error_details = {
                    "status": False,
                    "value_status": False,
                    "value": {"Missing Position Topics": error_msg}
                }
                base_log_parser_module.ulg_err["Position Data Error"] = [error_details]
                return base_log_parser_module
                
            # If all topics present, proceed with processing
            base_log_parser_module.vehicle_motion_state_instance = GetVehicleMotionStateTS(
                vehicle_local_position=base_log_parser_module.ulog_dict['vehicle_local_position'],
                vehicle_land_detected=base_log_parser_module.ulog_dict["vehicle_land_detected"],
                manual_control_setpoint=base_log_parser_module.ulog_dict['manual_control_setpoint'],
                ulog_config=base_log_parser_module.ulog_config
            )
            
            hover_ts, vehicle_motion_ts, fastforward_ts, vehicle_not_landed_indexes = base_log_parser_module.vehicle_motion_state_instance.get_motion_ts()
            
            if len(hover_ts) > base_log_parser_module.ulog_config.get_threshold("vehicle_motion_hover_count_min"):  
                base_log_parser_module.hover_ts = hover_ts
            if len(fastforward_ts) > base_log_parser_module.ulog_config.get_threshold("vehicle_motion_fastforward_count_min"):  
                base_log_parser_module.fastforward_ts = fastforward_ts
            if len(vehicle_motion_ts) > base_log_parser_module.ulog_config.get_threshold("vehicle_inmotion_count_min"):  
                base_log_parser_module.vehicle_motion_ts = vehicle_motion_ts
            base_log_parser_module.vehicle_not_landed_indexes = vehicle_not_landed_indexes

            return base_log_parser_module
            
        except Exception as e:
            error_msg = f"Error processing vehicle motion data: {str(e)}"
            logger.error(error_msg, exc_info=True)
            
            # Add error to base_log_parser_module
            error_details = {
                "status": False,
                "value_status": False,
                "value": {"Vehicle Motion Processing Error": error_msg}
            }
            base_log_parser_module.ulg_err["Position Data Error"] = [error_details]
            return base_log_parser_module

    def _update_and_validate_vehicle_motion_state(self, base_log_parser_module): 
        """Update and validate vehicle motion state"""
        # Process ULog data if validation passed
        base_log_parser_module = self._update_base_class_with_vehicle_motion_ts(base_log_parser_module)
        
        # Get timestamp windows
        base_log_parser_module.hover_ts_window = base_log_parser_module.vehicle_motion_state_instance.get_ts_windows(base_log_parser_module, "hover")
        base_log_parser_module.movement_ts_window = base_log_parser_module.vehicle_motion_state_instance.get_ts_windows(base_log_parser_module, "movement")
        base_log_parser_module.fastforward_ts_window = base_log_parser_module.vehicle_motion_state_instance.get_ts_windows(base_log_parser_module, "fastforward")

        # Add timestamps to results
        self.processed_results_list.append({
            "key": "Timestamps",
            "value": {
                "hover": base_log_parser_module.hover_ts_window,
                "movement": base_log_parser_module.movement_ts_window,
                "fastforward": base_log_parser_module.fastforward_ts_window
            }
        })
        
        return base_log_parser_module

    def _ulog_to_dict(self, base_log_parser_module): 
        """Convert ULog data structure to a dictionary for easier access"""
        data_dict = {}
        bat_count = 0
        noutputs = 0 # for actuator outputs
        for data in base_log_parser_module.ulog_object.data_list:
            if "battery_status" in data.name: 
                if bat_count == 0: 
                    data_dict["battery_status_0"] = data.data
                    bat_count += 1
                elif bat_count == 1: 
                    data_dict["battery_status_1"] = data.data
                    bat_count += 1
            if "actuator_outputs" in data.name: 
                noutputs = data.data['noutputs']    
                if base_log_parser_module.ulog_config.drone_type == "altax":
                    if len(noutputs) > 0 and noutputs[0] == 8:
                        data_dict['actuator_outputs_0'] = data.data
                    if len(noutputs) > 1 and noutputs[1] == 4:
                        data_dict['actuator_outputs_1'] = data.data
                elif base_log_parser_module.ulog_config.drone_type == "astro":
                    if len(noutputs) > 0 and noutputs[0] == 4:
                        data_dict['actuator_outputs_0'] = data.data
                    if len(noutputs) > 1 and noutputs[1] == 4:
                        data_dict['actuator_outputs_1'] = data.data
            else: 
                data_dict[data.name] = data.data

        return data_dict

    def _validate_required_topics(self, base_log_parser_module):
        """Validate required topics against production log"""
        try:
            # Get current and production topics
            current_topics = {d.name for d in base_log_parser_module.ulog_object.data_list}
            prod_topics = self._get_production_topics(base_log_parser_module)
            
            # Compare topics (excluding gimbal)
            missing_topics = {topic for topic in prod_topics - current_topics if "gimbal" not in topic}
            
            if missing_topics:
                error_msg = f"Required topics missing: {', '.join(missing_topics)}"
                logger.error(error_msg)
                
                validation_result = {
                    "status": True,  # True because no error, just missing data
                    "value_status": False,
                    "value": {"Missing Required Topics": error_msg}
                }
                base_log_parser_module.validation_results["required_topics"] = validation_result
                base_log_parser_module.ulg_err["Required Topics Error"] = [validation_result]
                
                # Log detailed error
                self._log_validation_error(base_log_parser_module, prod_topics, current_topics, missing_topics)
            
            return base_log_parser_module
            
        except Exception as e:
            return self._handle_validation_error(base_log_parser_module, e)

    def _get_production_topics(self, base_log_parser_module):
        """Get topics from production log"""
        prod_log_path = f"config/prod_logs/{base_log_parser_module.ulog_config.drone_type}-{base_log_parser_module.ulog_config.fw_version}-ffprod.ulg"
        with open(prod_log_path, 'rb') as prod_log:
            prod_ulog = ULog(prod_log)
            return {d.name for d in prod_ulog.data_list}

    def _log_validation_error(self, base_module, prod_topics, current_topics, missing_topics):
        """Log detailed validation error information"""
        logger.error(f"Missing topics: {missing_topics}")

    def _handle_validation_error(self, base_module, error):
        """Handle validation exceptions"""
        error_msg = f"Error during topic validation: {str(error)}"
        logger.error(error_msg, exc_info=True)
        
        validation_result = {
            "status": False,
            "value_status": False,
            "value": {"Topic Validation Error": error_msg}
        }
        base_module.validation_results["validation_error"] = validation_result
        base_module.ulg_err["Required Topics Error"] = [validation_result]
        return base_module

    def _validate_missing_topics(self,missing_topics): 
        logger.info(f'validating missing ulog topics...')
        print(missing_topics)

    def get_results(self):
        """Public method to get processing results with caching optimization"""
        # OPTIMIZATION: Check cache first for single file processing
        if (self.processing_mode == "single" and 
            self.ulog_files and 
            len(self.ulog_files) == 1 and 
            hasattr(self.ulog_files[0], 'filename')):
            
            file_path = self.ulog_files[0].filename
            cached_results, cached_module = self._get_cached_results(file_path)
            
            if cached_results is not None and cached_module is not None:
                logger.info(f"[CACHE] Returning cached results for {os.path.basename(file_path)}")
                return cached_results, cached_module
        
        # Process normally if not cached
        logger.info("[CACHE] No cache hit, processing normally")
        processed_results, base_log_parser_module = self._process_ulg_and_get_result()
        
        # OPTIMIZATION: Store results in cache after processing
        if (self.processing_mode == "single" and 
            self.ulog_files and 
            len(self.ulog_files) == 1 and 
            hasattr(self.ulog_files[0], 'filename') and
            processed_results is not None):
            
            file_path = self.ulog_files[0].filename
            self._store_cached_results(file_path, processed_results, base_log_parser_module)
        
        return processed_results, base_log_parser_module