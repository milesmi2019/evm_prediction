from abc import ABC, abstractmethod


# Abstract base class for observers
class Observer(ABC):
    @abstractmethod
    def update(self, test_result):
        pass


# Console observer
class ConsoleObserver(Observer):
    def update(self, test_result):
        print(f"\n[Console] Test {test_result['test_type']} Result: {test_result['status']}")
        print(f"Details: {test_result}")


# GUI observer (updates UI)
class GUIObserver(Observer):
    def __init__(self, ui_element):
        self.ui = ui_element

    def update(self, test_result):
        # New: Include EVM image path if present
        image_info = f"EVM Image Saved: {test_result['evm_image_path']}\n" if "evm_image_path" in test_result else ""
        self.ui.append(
            f"Test {test_result['test_type']} {test_result['status']}\n"
            f"{test_result}\n"
            f"{image_info}\n"
        )

# Test subject (manages observers)
class TestSubject:
    def __init__(self):
        self.observers = []

    def attach(self, observer):
        self.observers.append(observer)

    def notify(self, test_result):
        for observer in self.observers:
            observer.update(test_result)
