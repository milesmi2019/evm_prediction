from abc import ABC, abstractmethod
import os

# Abstract base class for instruments
class Instrument(ABC):
    @abstractmethod
    def connect(self):
        pass

    @abstractmethod
    def disconnect(self):
        pass

    @abstractmethod
    def send_command(self, cmd):
        pass


# Signal Generator (N5182B) - Added TX test signal configuration
class N5182B(Instrument):
    def __init__(self, addr):
        self.addr = addr
        self.connected = False

    def connect(self):
        self.connected = True
        return f"Connected to N5182B at {self.addr}"

    def disconnect(self):
        self.connected = False
        return f"Disconnected N5182B at {self.addr}"

    def send_command(self, cmd):
        if not self.connected:
            raise ConnectionError("Instrument not connected")
        return f"N5182B executed: {cmd}"

    def set_rf(self, status):
        cmd = f":OUTPut:STATe {1 if status else 0}"
        return self.send_command(cmd)

    # New: Configure TX modulated signal (for EVM/ACLR testing)
    def set_modulation(self, mod_type, bandwidth):
        cmd1 = f":SOURce:MODulation:TYPE {mod_type}"
        cmd2 = f":SOURce:BANDwidth {bandwidth}"
        self.send_command(cmd1)
        self.send_command(cmd2)
        return f"Set modulation: {mod_type}, bandwidth: {bandwidth}"


# Spectrum Analyzer (N9020B) - Added EVM/ACLR/CCDF measurement methods
class N9020B(Instrument):
    def __init__(self, addr):
        self.addr = addr
        self.connected = False

    def connect(self):
        self.connected = True
        return f"Connected to N9020B at {self.addr}"

    def disconnect(self):
        self.connected = False
        return f"Disconnected N9020B at {self.addr}"

    def send_command(self, cmd):
        if not self.connected:
            raise ConnectionError("Instrument not connected")
        return f"N9020B executed: {cmd}"

    def measure_rssi(self):
        return self.send_command(":MEASure:RSSI?")

    # New: Measure EVM (Error Vector Magnitude)
    def measure_evm(self):
        cmd = ":MEASure:EVM? :FORMat REAL,3"
        return float(self.send_command(cmd).split(":")[1])  # Simulated numeric result

        # New: Save EVM measurement image to local path
    def save_evm_image(self, file_path):
        """Simulate saving EVM image from instrument to local file"""
        if not self.connected:
            raise ConnectionError("Instrument not connected")

        # Ensure directory exists
        dir_path = os.path.dirname(file_path)
        os.makedirs(dir_path, exist_ok=True)

        # Simulate instrument saving image (in real scenario, this would use SCPI commands)
        with open(file_path, 'w') as f:
            f.write("EVM_IMAGE_SIMULATED_DATA")  # Represents actual image data

        return f"EVM image saved to {file_path}"

    # New: Measure ACLR (Adjacent Channel Leakage Ratio)
    def measure_aclr(self):
        cmd = ":MEASure:ACLR? :FORMat REAL,3"
        return {
            "aclr_plus1": float(self.send_command(cmd).split(":")[1]),
            "aclr_minus1": float(self.send_command(cmd).split(":")[2])
        }

    # New: Measure CCDF (Complementary Cumulative Distribution Function)
    def measure_ccdf(self, threshold):
        cmd = f":MEASure:CCDF? {threshold} :FORMat REAL,3"
        return float(self.send_command(cmd).split(":")[1])

# Power Meter (E4416A) - Added power measurement methods
class E4416A(Instrument):
    def __init__(self, addr):
        self.addr = addr
        self.connected = False

    def connect(self):
        self.connected = True
        return f"Connected to E4416A at {self.addr}"

    def disconnect(self):
        self.connected = False
        return f"Disconnected E4416A at {self.addr}"

    def send_command(self, cmd):
        if not self.connected:
            raise ConnectionError("Instrument not connected")
        return f"E4416A executed: {cmd}"

    def measure_max_power(self):
        cmd = ":MEASure:POWer:MAX?"
        return float(self.send_command(cmd).split(":")[1])

    def measure_avg_power(self):
        cmd = ":MEASure:POWer:AVERage?"
        return float(self.send_command(cmd).split(":")[1])

    def measure_peak_power(self):
        cmd = ":MEASure:POWer:PEAK?"
        return float(self.send_command(cmd).split(":")[1])

    def measure_rms(self):
        cmd = ":MEASure:POWer:RMS?"
        return float(self.send_command(cmd).split(":")[1])



class InstrumentFactory:
    @staticmethod
    def create(inst_type, addr):
        if inst_type == "N5182B":
            return N5182B(addr)
        elif inst_type == "N9020B":
            return N9020B(addr)
        elif inst_type == "E4416A":
            return E4416A(addr)
        else:
            raise ValueError(f"Unsupported instrument: {inst_type}")


# Instrument Factory
class InstrumentFactory:
    @staticmethod
    def create(inst_type, addr):
        if inst_type == "N5182B":
            return N5182B(addr)
        elif inst_type == "N9020B":
            return N9020B(addr)
        elif inst_type == "E4416A":
            return E4416A(addr)
        else:
            raise ValueError(f"Unsupported instrument: {inst_type}")
