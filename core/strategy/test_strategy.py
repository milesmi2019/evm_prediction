from abc import ABC, abstractmethod
from core.singleton.config import ConfigSingleton
from core.singleton.logger import LoggerSingleton
from utils.llm_service import LLMService
from core.instrument import instrument_factory
import time
from datetime import datetime
import os

class BaseTest(ABC):
    def __init__(self):
        self.config = ConfigSingleton()
        self.logger = LoggerSingleton().get_logger()
        self.llm_service = LLMService()
        self.max_retries = self.config.getint("RETRY", "max_retries", fallback=2)
        self.retry_delay = self.config.getint("RETRY", "retry_delay", fallback=3)
        self.mock_enabled = self.config.getboolean("SYSTEM", "mock_mode", fallback=False)
        self.instruments = self._init_instruments()

    def _init_instruments(self):
        """real instruments"""
        instruments = {}
        if not self.mock_enabled:
            try:
                # get instrument address from config file
                sg_type = self.config.get("INSTRUMENTS", "signal_generator_type", fallback="N5182B")
                sg_addr = self.config.get("INSTRUMENTS", "signal_generator_addr", fallback="GPIB0::18::INSTR")
                sa_type = self.config.get("INSTRUMENTS", "spectrum_analyzer_type", fallback="N9020B")
                sa_addr = self.config.get("INSTRUMENTS", "spectrum_analyzer_addr", fallback="GPIB0::19::INSTR")
                pm_type = self.config.get("INSTRUMENTS", "power_meter_type", fallback="E4416A")
                pm_addr = self.config.get("INSTRUMENTS", "power_meter_addr", fallback="GPIB0::20::INSTR")

                # new instant of instruments
                instruments["sg"] = instrument_factory.InstrumentFactory.create(sg_type, sg_addr)
                instruments["sa"] = instrument_factory.InstrumentFactory.create(sa_type, sa_addr)
                instruments["pm"] = instrument_factory.InstrumentFactory.create(pm_type, pm_addr)

                # connect all instruments
                for name, instr in instruments.items():
                    self.logger.info(instr.connect())

            except Exception as e:
                self.logger.error(f"insturment connect failed: {str(e)}", exc_info=True)
                raise
        return instruments

    def run(self, params):
        self.mock_enabled = params.get("mock_mode", self.mock_enabled)
        retry_count = 0
        ai_retry_count = 0
        final_result = None
        current_params = params.copy()

        while retry_count <= self.max_retries:
            try:
                self._setup()
                result = self._execute_test(current_params)
                result = self._complete_result_fields(result, retry_count)

                if result["status"] == "PASS":
                    final_result = result
                    break
                else:
                    retry_count += 1
                    # AI Retest logic: only triggered after enabled AI retest and retry failed
                    if (self.config.getboolean("AI_RETEST", "enabled") and
                            ai_retry_count < self.config.getint("AI_RETEST", "max_ai_retries")):

                        ai_retry_count += 1
                        self.logger.info(f"trgger AI retest (No.{ai_retry_count}times）...")
                        # call LLM analysis
                        current_params = self._ai_adjust_params(result, current_params)
                        self.logger.info(f"AI parameter optimaze: {current_params}")
                    else:
                        self.logger.warning(f"test failed(No.{retry_count}/{self.max_retries} times)")

                    time.sleep(self.retry_delay)
            except Exception as e:
                retry_count += 1
                self.logger.error(f"test error (No.{retry_count}/{self.max_retries} times）: {str(e)}")
                time.sleep(self.retry_delay)
            finally:
                self._cleanup()

        if not final_result or final_result["status"] == "FAIL":
            final_result = self._handle_final_failure(result, retry_count)
        return final_result

    def _complete_result_fields(self, result, retry_count):
        """additional string"""
        base_fields = {
            "retries_used": retry_count,
            "timestamp": datetime.now().isoformat(),
            "mock_mode": self.mock_enabled,
            "serial_no": result.get("serial_no", "MOCK_SN12345"),
            "product_type": result.get("product_type", "blade20_35")
        }
        return {**base_fields,** result}

    def _handle_final_failure(self, result, retry_count):
        """handle final failure result"""
        result["retries_used"] = retry_count
        result["llm_analysis"] = self.llm_service.analyze_failure(result)
        self.logger.error(f"failure ,result: {result}")
        return result

    @abstractmethod
    def _execute_test(self, params):
        pass

    def _setup(self):
        """prepare"""
        if not self.mock_enabled and self.instruments:
            # VSG Default RF on
            self.instruments["sg"].set_rf(True)

    def _cleanup(self):
        """test clear after run"""
        if not self.mock_enabled and self.instruments:
            # turn off RF
            self.instruments["sg"].set_rf(False)
            for name, instr in self.instruments.items():
                self.logger.info(instr.disconnect())
        self.logger.info(f"Test clear completed（Mock mode: {self.mock_enabled}）")

    def _ai_adjust_params(self, failed_result, current_params):
        """based on LLM analysis adjust test parameter"""
        # get LLM analysis result
        analysis = self.llm_service.analyze_failure(failed_result)

        # pick up key advice( can use prompt to feedback structure json file)
        adjusted_params = current_params.copy()

        # sample : Tx test para fine tune
        if failed_result["test_type"] == "TX":
            if "EVM too high" in analysis or "PA distortion" in analysis:
                # lower OUTPUT power or adjust modulation type
                adjusted_params["power"] = current_params.get("power", 24.0) - 1.0
                adjusted_params["mod_type"] = "QPSK"  # switch to low standard modulation type

            if "ACLR" in analysis or "ACPR" in analysis:
                # turn down the Power
                adjusted_params["power"] = current_params.get("power", 24.0) - 0.5

        # sample: RX parameter setup
        elif failed_result["test_type"] == "RX":
            if "RSSI" in analysis or "BER too high" in analysis:
                # raise power
                adjusted_params["input_power"] = current_params.get("input_power", -110) + 2.0

        return adjusted_params


class TxTest(BaseTest):
    def _execute_test(self, params):
        self.logger.info(f"start TX testing（Mock mode: {self.mock_enabled}）")

        if self.mock_enabled:
            evm = params.get("mock_evm", 6.8)
            aclr_plus1 = params.get("mock_aclr_plus1", -38)
            aclr_minus1 = params.get("mock_aclr_minus1", -35)
            return {
                "test_type": "TX",
                "freq": int(params.get("freq", 3500000000)),
                "power": float(params.get("power", 24.0)),
                "mod_type": params.get("mod_type", "QPSK"),
                "evm": evm,
                "aclr_plus1": aclr_plus1,
                "aclr_minus1": aclr_minus1,
                "ccdf": 0.08,
                "evm_image_path": os.path.join("evm_images", "mock_evm.png"),
                "status": "PASS" if evm < 5 else "FAIL"
            }

        # real instrument TX test logic
        sg = self.instruments["sg"]
        sa = self.instruments["sa"]

        # setup VSG
        sg.set_modulation(params["mod_type"], params["bandwidth"])
        sg.send_command(f":FREQ {params['freq']}")
        sg.send_command(f":POW {params['power']}")

        # VSA measure
        evm = sa.measure_evm()
        aclr = sa.measure_aclr()
        ccdf = sa.measure_ccdf(params["ccdf_threshold"])
        evm_image_path = self._save_evm_image(sa, params)

        return {
            "test_type": "TX",
            "freq": params["freq"],
            "power": params["power"],
            "mod_type": params["mod_type"],
            "evm": evm,
            "aclr_plus1": aclr["aclr_plus1"],
            "aclr_minus1": aclr["aclr_minus1"],
            "ccdf": ccdf,
            "evm_image_path": evm_image_path,
            "status": "PASS" if evm < 5 and aclr["aclr_plus1"] <= -45 else "FAIL"
        }

    def _save_evm_image(self, sa, params):
        """Save EVM images"""
        evm_dir = self.config.get("PATHS", "evm_image_dir", fallback="evm_images")
        os.makedirs(evm_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        freq_mhz = int(params["freq"]) // 1_000_000
        path = os.path.join(evm_dir, f"evm_{timestamp}_{freq_mhz}mhz.png")
        sa.save_evm_image(path)
        return path


class RxTest(BaseTest):
    def _execute_test(self, params):
        self.logger.info(f"start RX testing (Mock mode: {self.mock_enabled}）")

        if self.mock_enabled:
            sensitivity = params.get("mock_sensitivity", -102)
            ber = params.get("mock_ber", 1.2e-3)
            noise_figure = params.get("mock_noise_figure", 5.2)
            return {
                "test_type": "RX",
                "freq": int(params.get("freq", 3500000000)),
                "bandwidth": params.get("bandwidth", 20),
                "sensitivity": sensitivity,
                "ber": ber,
                "noise_figure": noise_figure,
                "status": "PASS" if sensitivity <= -105 and ber <= 1e-3 else "FAIL"
            }

        # real instrument RX test logic sample
        sg = self.instruments["sg"]
        sa = self.instruments["sa"]

        sg.set_modulation(params["mod_type"], params["bandwidth"])
        sg.send_command(f":FREQ {params['freq']}")
        sg.send_command(f":POW -110")  # RSSI TEST start Power

        # mock RSSI and BER measure (change command based on real state)
        sensitivity = -106  # sample
        ber = 8e-4
        noise_figure = 4.8

        return {
            "test_type": "RX",
            "freq": params["freq"],
            "bandwidth": params["bandwidth"],
            "sensitivity": sensitivity,
            "ber": ber,
            "noise_figure": noise_figure,
            "status": "PASS" if sensitivity <= -105 and ber <= 1e-3 else "FAIL"
        }


class PowerTest(BaseTest):
    def _execute_test(self, params):
        self.logger.info(f"start Power test（Mock mode: {self.mock_enabled}）")

        if self.mock_enabled:
            max_power = params.get("mock_max_power", 26.5)
            avg_power = params.get("mock_avg_power", 24.2)
            peak_power = params.get("mock_peak_power", 29.1)
            return {
                "test_type": "POWER",
                "freq": int(params.get("freq", 3500000000)),
                "max_power": max_power,
                "avg_power": avg_power,
                "peak_power": peak_power,
                "power_rms": avg_power * 0.98,
                "status": "PASS" if max_power >= 28 else "FAIL"
            }

        # real power meter config
        sg = self.instruments["sg"]
        pm = self.instruments["pm"]

        sg.send_command(f":FREQ {params['freq']}")
        sg.send_command(f":POW {params['test_power']}")

        max_power = pm.measure_max_power()
        avg_power = pm.measure_avg_power()
        peak_power = pm.measure_peak_power()
        power_rms = pm.measure_rms()

        return {
            "test_type": "POWER",
            "freq": params["freq"],
            "max_power": max_power,
            "avg_power": avg_power,
            "peak_power": peak_power,
            "power_rms": power_rms,
            "status": "PASS" if max_power >= 28 else "FAIL"
        }