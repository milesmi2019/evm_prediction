from core.singleton.config import ConfigSingleton
from core.singleton.logger import LoggerSingleton
from openai import OpenAI
import time
from datetime import datetime
from requests.exceptions import ConnectionError, Timeout

class LLMService:
    def __init__(self):

        self.config = ConfigSingleton()
        self.logger = LoggerSingleton().get_logger()
        self.llm_enabled = self.config.get("LLM", "enabled", fallback="False").lower() == "true"
        self.model = self.config.get("LLM", "model", fallback="gpt-3.5-turbo")
        self.api_key = self.config.get("LLM", "api_key", fallback="")
        self.client = OpenAI(api_key=self.api_key)
        self._validate_config()


    def _validate_config(self):
        """verify LLM config"""
        if self.llm_enabled:
            if not self.api_key:
                self.logger.warning("LLM enable but API key not ready ,auto change to mock mode")
                self.llm_enabled = False
            if self.model not in ["gpt-3.5-turbo", "gpt-4"]:
                self.logger.warning(f"not supported model{self.model}，auto use gpt-3.5-turbo")
                self.model = "gpt-3.5-turbo"

    def analyze_failure(self, test_result):
        """use LLM analysis failure reason"""
        if not self.llm_enabled:
            return self._mock_failure_analysis(test_result)

        try:
            prompt = self._build_prompt(test_result)
            # timeout and retry
            for attempt in range(2):  # 1 time retry
                try:
                    response = self.client.chat.completions.create(
                        model=self.model,
                        messages=[{"role": "user", "content": prompt}],
                        temperature=0.3,
                    )
                    analysis = response.choices[0].message.content
                    self.logger.info(f"LLM analysis result:\n{analysis}")
                    return analysis
                except (ConnectionError, Timeout):
                    if attempt < 1:
                        self.logger.warning("LLM connect timeout,retry...")
                        time.sleep(2)
                        continue
                    raise

        except Exception as e:
            self.logger.error(f"LLM analysis failed: {str(e)}", exc_info=True)
            return self._mock_failure_analysis(test_result)

    def _build_prompt(self, test_result):
        return f"""
        analysis test failed reason as below and response as JSON type：
        {{
            "root_cause": "Describe the root cause in one sentence.",
            "adjust_params": {{
                "param1": "Recommended value",
                "param2": "Recommended value"
            }},
            "confidence": Confidence score from 0 to 1
        }}

        Test details:
        - Type: {test_result['test_type']}
        - parameter: {test_result}
        - Reasons for failure: status={test_result['status']}
        """

    def _get_key_metrics(self, test_result):
        """Extract key indicators based on test types"""
        if test_result["test_type"] == "TX":
            return f"EVM={test_result.get('evm', 'N/A')}%, ACLR={test_result.get('aclr_plus1', 'N/A')}dBc"
        elif test_result["test_type"] == "RX":
            return f"RSSI={test_result.get('sensitivity', 'N/A')}dBm"
        elif test_result["test_type"] == "POWER":
            return f"MAX Power={test_result.get('max_power', 'N/A')}dBm"
        return "N/A"

    def _mock_failure_analysis(self, test_result):
        """Improve Mock analysis to cover more test types"""
        test_type = test_result["test_type"]
        if test_type == "TX":
            return f"""
            Mock Analysis (TX Failed):
            1. Possible reasons: EVM={test_result['evm']}% more than 5% limit - could be power amplifier distortion
            2. Recommended repairs: 1) Check VSG modulation parameters; 2) Calibrate the DUT power amplifier; 3) Reconnect the test cables.
            """
        elif test_type == "RX":
            return f"""
            Mock analysis（RX fail）:
            1. Possible reasons: RSSI{test_result['sensitivity']}dBm not meet -105dBm requriement - Excessive attenuation in the receiver link
            2. Recommended repairs: 1) check LNA gain setup 2) check RF switch Insertion loss 3) re calibration for RX link
            """
        elif test_type == "POWER":
            return f"""
            Mock analysis（Power test failed）:
            1. Possible reasons: Max Power{test_result['max_power']}dBm lower than 28dBm spec - PA output error
            2. Recommended repairs: 1) Check the power supply voltage.2) Adjust the PA bias.3) Verify the power meter calibration status.
            """
        return f"Mock analysis（{test_type}failed）: It could be an instrument connection problem or parameter mismatch."