"""Launch Maker Price 3D."""
import os
import sys
import tempfile
from pathlib import Path


def main():
    smoke = '--smoke-test' in sys.argv
    if smoke:
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    from PySide6.QtWidgets import QApplication
    from makerprice.classic_ui import MainWindow
    from PySide6.QtGui import QIcon
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(str(Path(__file__).resolve().parent / 'assets' / 'favicon.ico')))
    app.setOrganizationName('CleitinhoDEV')
    app.setApplicationName('MakerPrice3D-Studio')
    if smoke:
        with tempfile.TemporaryDirectory() as folder:
            window = MainWindow(folder)
            window.show()
            app.processEvents()
            assert window.result is not None
            assert not window.windowIcon().pixmap(16, 16).isNull()
            window.show_about()
            assert not window.about_dialog.windowIcon().pixmap(88, 88).isNull()
            window.about_dialog.close()
            from makerprice.i18n import LANGUAGES, tr
            for code in LANGUAGES:
                window.change_language(code)
                window.show_help()
                assert tr('Resina 1 kg (R$)') in window.help_dialog.article.toPlainText()
                assert window.fields['material.resina'].toolTip()
                if code != 'en':
                    assert not app._qt_language.isEmpty(), code
            window.help_dialog.close()
            from PySide6.QtCore import QEventLoop, QTimer
            from makerprice.classic_tools import CurrencyDialog
            # Exercise the actual packaged signal and parser without relying on a live service.
            dialog = CurrencyDialog(50, window, 'data:application/json,%7B%22rates%22:%7B%22USD%22:0.2%7D%7D')
            loop = QEventLoop()
            dialog.reply.finished.connect(loop.quit)
            QTimer.singleShot(3000, loop.quit)
            loop.exec()
            assert dialog.labels['USD'].text() == 'USD: 10,00'
            dialog.close()
            assert window.save()
            window.write_pdf(Path(folder) / 'smoke.pdf')
            assert len(window.library.list()) == 1
            window.close()
        return 0
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())
