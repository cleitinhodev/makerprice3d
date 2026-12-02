from .i18n import tr
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel,
                               QListWidget, QMessageBox, QPushButton, QTextBrowser, QVBoxLayout)

from . import __version__
from .guide import SECTIONS, section_html


class HelpDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(tr('Ajuda · Maker Price 3D'))
        self.resize(830, 540)
        outer = QVBoxLayout(self)
        row = QHBoxLayout()
        outer.addLayout(row)
        self.topics = QListWidget()
        self.topics.setAccessibleName(tr('Tópicos de ajuda'))
        self.topics.setMaximumWidth(225)
        self.topics.setStyleSheet('QListWidget {background:#131c29; border:1px solid #35445b; border-radius:8px;} QListWidget::item {padding:8px;} QListWidget::item:selected {background:#24504f; color:white;}')
        self.topics.addItems([tr(section[0]) for section in SECTIONS])
        row.addWidget(self.topics)
        self.article = QTextBrowser()
        self.article.setStyleSheet('background:#171f2b; border:1px solid #35445b; border-radius:8px;')
        self.article.document().setDocumentMargin(18)
        row.addWidget(self.article, 1)
        self.topics.currentRowChanged.connect(self.show_topic)
        self.topics.setCurrentRow(0)
        close = QPushButton(tr('Fechar'))
        close.clicked.connect(self.close)
        outer.addWidget(close, alignment=Qt.AlignRight)

    def show_topic(self, index):
        self.article.setHtml(section_html(index))
        self.article.verticalScrollBar().setValue(0)


class AboutDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(tr('Sobre · Maker Price 3D'))
        self.setMinimumWidth(365)
        box = QVBoxLayout(self)
        box.setContentsMargins(26, 22, 26, 22)
        box.setSpacing(10)
        icon = QLabel()
        icon.setPixmap(self.windowIcon().pixmap(88, 88))
        box.addWidget(icon, alignment=Qt.AlignCenter)
        title = QLabel('Maker Price 3D')
        title.setStyleSheet('font-size:26px; font-weight:bold;')
        box.addWidget(title, alignment=Qt.AlignCenter)
        box.addWidget(QLabel(f"{tr('Versão')} {__version__}  ·  CleitinhoDEV"), alignment=Qt.AlignCenter)
        box.addSpacing(8)
        for caption, url in [('Visitar Bugzinho', 'https://bugzinho.com'),
                             ('♥  Apoiar o projeto', 'https://bugzinho.com/donate'),
                             ('Código no GitHub', 'https://github.com/cleitinhodev/makerprice3d')]:
            link = QPushButton(tr(caption))
            link.setToolTip(url)
            if '/donate' in url:
                link.setStyleSheet('QPushButton {background:#613047; color:#ffd3e4;} QPushButton:hover {background:#793a57;}')
            link.setCursor(Qt.PointingHandCursor)
            link.clicked.connect(lambda checked=False, target=url: self.open_link(target))
            box.addWidget(link)

    def open_link(self, url):
        if not QDesktopServices.openUrl(QUrl(url)):
            QMessageBox.information(self, tr('Abrir link'), tr('Abra este endereço no seu navegador:') + '\n' + url)
