from .i18n import tr
from math import floor
from PySide6.QtCore import Qt, QRectF, QVariantAnimation, QEasingCurve, QSize
from PySide6.QtGui import QFont, QFontDatabase, QFontMetricsF, QPainter, QColor, QPen
from PySide6.QtWidgets import QWidget, QSizePolicy, QFrame


class PriceDisplay(QWidget):
    def __init__(self):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)
        self.setMinimumHeight(46)
        families = set(QFontDatabase.families())
        self.face = next((f for f in ('Agency FB', 'Bahnschrift SemiCondensed', 'Arial Narrow',
                                      'DejaVu Sans Condensed', 'Bahnschrift') if f in families), self.font().family())
        self.target = ''
        self.start_digits = ''
        self.position = 1.
        self.animated = True
        self.animation = QVariantAnimation(self)
        self.animation.setStartValue(0.)
        self.animation.setEndValue(1.)
        self.animation.setDuration(420)
        self.animation.setEasingCurve(QEasingCurve.OutCubic)
        self.animation.valueChanged.connect(self.advance)

    def sizeHint(self):
        return QSize(200, 94)

    def text(self):
        return self.target

    def setText(self, value):
        if value == self.target:
            return
        old = self.target
        self.animation.stop()
        self.start_digits = old.rjust(len(value))[-len(value):]
        self.target = value
        self.setAccessibleName(tr('Preço total') + ' ' + value)
        if old and self.animated and value.startswith('R$'):
            self.advance(0.)
            self.animation.start()
        else:
            self.advance(1.)

    def set_animated(self, enabled):
        self.animated = enabled
        if not enabled:
            self.animation.stop()
            self.advance(1.)

    def advance(self, value):
        self.position = value
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setPen(QColor('#ffffff'))
        font = QFont(self.face)
        font.setBold(True)
        for px in range(min(88, self.height()), 5, -1):
            font.setPixelSize(px)
            metrics = QFontMetricsF(font)
            digit = max(metrics.horizontalAdvance(str(n)) for n in range(10))
            widths = [digit if c.isdigit() else metrics.horizontalAdvance(c) for c in self.target]
            if sum(widths) <= self.width()-4 and metrics.height() <= self.height():
                break
        painter.setFont(font)
        height = metrics.height()
        top = (self.height()-height)/2
        x = (self.width()-sum(widths))/2
        for i, (char, width) in enumerate(zip(self.target, widths)):
            cell = QRectF(x, top, width, height)
            if self.position < 1 and char.isdigit():
                old = self.start_digits[i]
                start = int(old) if old.isdigit() else 0
                phase = start + self.position * (10 + (int(char)-start) % 10)
                offset = (phase-floor(phase))*height
                painter.save()
                painter.setClipRect(cell)
                for step in (0, 1):
                    painter.drawText(cell.translated(0, step*height-offset), Qt.AlignCenter, str((floor(phase)+step)%10))
                painter.restore()
            else:
                painter.drawText(cell, Qt.AlignCenter, char)
            x += width


class NeonPanel(QFrame):
    def __init__(self, color):
        super().__init__()
        self.tint = QColor(color)
        self.glow = True

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.glow:
            painter = QPainter(self)
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setBrush(Qt.NoBrush)
            for inset, alpha in ((2, 38), (3, 23), (4, 12)):
                self.tint.setAlpha(alpha)
                painter.setPen(QPen(self.tint, 1))
                painter.drawRoundedRect(QRectF(self.rect()).adjusted(inset,inset,-inset,-inset), 8-inset, 8-inset)
