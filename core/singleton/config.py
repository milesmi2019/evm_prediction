import configparser
import os

class ConfigSingleton:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.parser = configparser.ConfigParser()
            # load config file
            config_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "config.ini")
            if not os.path.exists(config_path):
                config_path = "config.ini"
            cls._instance.parser.read(config_path, encoding="utf-8")
        return cls._instance

    def get(self, section, option, fallback=None):
        try:
            return self.parser.get(section, option)
        except (configparser.NoSectionError, configparser.NoOptionError):
            return fallback

    def getint(self, section, option, fallback=None):
        try:
            return self.parser.getint(section, option)
        except (configparser.NoSectionError, configparser.NoOptionError, ValueError):
            return fallback

    def getfloat(self, section, option, fallback=None):
        try:
            return self.parser.getfloat(section, option)
        except (configparser.NoSectionError, configparser.NoOptionError, ValueError):
            return fallback

    def getboolean(self, section, option, fallback=None):
        try:
            return self.parser.getboolean(section, option)
        except (configparser.NoSectionError, configparser.NoOptionError, ValueError):
            return fallback

    def get_section(self, section):
        if section not in self.parser.sections():
            return {}
        return dict(self.parser[section])