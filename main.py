import sys
from PyQt5.QtWidgets import QApplication
from ui.rru_test import RRUTestWindow

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = RRUTestWindow()
    window.setWindowTitle("RRU RF Test System")
    window.show()
    sys.exit(app.exec_())