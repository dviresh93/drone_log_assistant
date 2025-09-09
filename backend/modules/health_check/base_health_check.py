from abc import ABC, abstractmethod
import logging

logger = logging.getLogger(__name__)

class BaseHealthCheck(ABC):
    def __init__(self, base_module_class):
        self.base_module_class = base_module_class
        self.required_topics = self.get_required_topics()
        self.topic_data = {}
        self.validation_result = self._validate_and_load_topics()

    @abstractmethod
    def get_required_topics(self):
        """Each module must define its required topics"""
        pass

    def _validate_and_load_topics(self):
        """Validate and load required topics"""
        missing_topics = []
        
        for topic in self.required_topics:
            if topic in self.base_module_class.ulog_dict:
                self.topic_data[topic] = self.base_module_class.ulog_dict[topic]
            else:
                missing_topics.append(topic)
        
        if missing_topics:
            error_msg = f"Required topics not available: {', '.join(missing_topics)}"
            logger.warning(error_msg)
            return {
                "status": True,  # True because no error, just missing data
                "value_status": False,
                "value": {
                    "Missing Topics": error_msg
                }
            }
        return None

    def process_data(self):
        """Base process_data implementation"""
        if self.validation_result:
            return self.validation_result
        return self.process_data()

    @abstractmethod
    def process_data(self):
        """Each module must implement its processing logic"""
        pass 