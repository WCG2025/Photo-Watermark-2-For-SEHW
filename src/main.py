"""
主程序入口
"""

import sys
from PySide6.QtWidgets import QApplication
from gui import MainWindow


def main():
    """主函数"""
    app = QApplication(sys.argv)
    app.setApplicationName("照片水印工具")
    app.setOrganizationName("PhotoWatermark")
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
