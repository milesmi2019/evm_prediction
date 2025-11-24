import logging
from pathlib import Path
from datetime import datetime


class LoggerSingleton:
    _instance = None

    def __new__(cls, log_dir="logs"):
        if not cls._instance:
            cls._instance = super().__new__(cls)
            Path(log_dir).mkdir(exist_ok=True)
            log_file = f"{log_dir}/rf_test_{datetime.now().strftime('%Y%m%d')}.log"

            cls._instance.logger = logging.getLogger("RFTestSystem")
            cls._instance.logger.setLevel(logging.INFO)

            formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")

            # File + console output
            file_handler = logging.FileHandler(log_file)
            console_handler = logging.StreamHandler()
            file_handler.setFormatter(formatter)
            console_handler.setFormatter(formatter)

            cls._instance.logger.addHandler(file_handler)
            cls._instance.logger.addHandler(console_handler)
        return cls._instance

    def get_logger(self):
        return self._instance.logger