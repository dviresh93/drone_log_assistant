import logging

logger = logging.getLogger(__name__)

class ResultFormatter:
    """
    Handles formatting of results for UI display and error reporting
    """
    def __init__(self, display_key_map, display_order):
        self.display_key_map = display_key_map
        self.display_order = display_order
    
    def format_error_for_display(self, error_info):
        """Format error information for UI display"""
        logger.debug(f"Formatting error for display: {error_info}")
        try:
            # Create a single error message that combines all errors
            error_messages = []
            
            for error_type, errors in error_info['errors'].items():
                if errors:  # Only process non-empty error lists
                    for error in errors:
                        if isinstance(error, dict):
                            if 'value' in error:
                                for key, msg in error['value'].items():
                                    error_messages.append(f"{key}: {msg}")
                            else:
                                for key, value in error.items():
                                    if isinstance(value, dict):
                                        for k, v in value.items():
                                            error_messages.append(f"{k}: {v}")
                                    else:
                                        error_messages.append(f"{key}: {value}")

            # Format the final error message
            formatted_error = {
                "key": "Error",
                "value": {
                    "File": error_info['filename'],
                    "Details": "\n".join(error_messages)
                }
            }

            logger.debug(f"Formatted error structure: {formatted_error}")
            return formatted_error

        except Exception as e:
            logger.error(f"Error in format_error_for_display: {str(e)}", exc_info=True)
            return {
                "key": "Error",
                "value": {
                    "Error": "Error formatting error message",
                    "Details": str(e)
                }
            }
    
    def format_batch_errors(self, error_list):
        """Format errors for batch processing mode"""
        logger.debug(f"\nFormatting batch errors: {error_list}")
        try:
            output = "The following files had processing errors:\n\n"
            
            for error_info in error_list:
                output += f"File: {error_info['filename']}\n"
                for error_type, errors in error_info['errors'].items():
                    if errors:
                        output += f"{error_type}:\n"
                        for error in errors:
                            if isinstance(error, dict):
                                for key, value in error.items():
                                    output += f"  - {key}: {value}\n"
            output += "\n"
            
            logger.debug(f"Formatted output: {output}")
            return output
        except Exception as e:
            logger.error(f"Error in format_batch_errors: {str(e)}", exc_info=True)
            return "Error formatting batch error messages"
    
    def format_and_return_results(self, is_single_file, batch_ulg_err_dict_list, processed_results_list, base_log_parser_module):
        """Format and return processing results based on mode"""
        if is_single_file:
            return processed_results_list, base_log_parser_module
        else:
            # Format all errors for batch mode
            formatted_results = []
            for error_info in batch_ulg_err_dict_list:
                formatted_results.append(self.format_error_for_display(error_info))
            
            # Return errors if any exist, otherwise return processed results
            batch_formatted_results = formatted_results if batch_ulg_err_dict_list else processed_results_list
            return batch_formatted_results, base_log_parser_module
    
    def get_sort_index(self, key):
        """Get the sort index for a key based on display order"""
        display_key = next(
            (dk for dk, v in self.display_key_map.items() if v == key), 
            key
        )
        try:
            return self.display_order.index(display_key)
        except ValueError:
            return len(self.display_order) 