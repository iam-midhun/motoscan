"""Reusable dashboard widgets."""
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget


class Panel(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("panel")


class MetricCard(Panel):
    def __init__(self, eyebrow: str, value: str, unit: str, detail: str, tone="blue", parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(5)
        self.eyebrow = QLabel(eyebrow.upper())
        self.eyebrow.setObjectName("eyebrow")
        self.value = QLabel(value)
        self.value.setObjectName("metricValue")
        self.value.setProperty("tone", tone)
        self.unit = QLabel(unit)
        self.unit.setObjectName("muted")
        self.detail = QLabel(detail)
        self.detail.setObjectName("smallMuted")
        layout.addWidget(self.eyebrow)
        layout.addWidget(self.value)
        layout.addWidget(self.unit)
        layout.addStretch(1)
        layout.addWidget(self.detail)


class GaugeWidget(QWidget):
    """Compact arc gauge drawn with QPainter."""
    def __init__(self, title: str, value: int | None, maximum: int, unit: str, color: str, parent=None):
        super().__init__(parent)
        self.title, self.value, self.maximum, self.unit, self.color = title, value, maximum, unit, QColor(color)
        self.setMinimumSize(155, 150)
        self.setSizePolicy(self.sizePolicy().horizontalPolicy(), self.sizePolicy().verticalPolicy())

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        side = min(self.width() - 20, self.height() - 20)
        rect = QRectF((self.width() - side) / 2, 14, side, side)
        p.setPen(QPen(QColor("#293746"), 10, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(rect, 225 * 16, -270 * 16)
        ratio = min(max(self.value / self.maximum, 0), 1) if self.value is not None else 0
        if ratio:
            p.setPen(QPen(self.color, 10, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawArc(rect, 225 * 16, int(-270 * ratio * 16))
        p.setPen(QColor("#EFF5FC"))
        p.setFont(QFont("Segoe UI", 21, QFont.Weight.DemiBold))
        value_text = f"{self.value:,}" if self.value is not None else "—"
        p.drawText(QRectF(0, rect.top() + side * .36, self.width(), 34), Qt.AlignmentFlag.AlignCenter, value_text)
        p.setPen(QColor("#8392A4"))
        p.setFont(QFont("Segoe UI", 9))
        p.drawText(QRectF(0, rect.top() + side * .36 + 33, self.width(), 20), Qt.AlignmentFlag.AlignCenter, self.unit)
        p.drawText(QRectF(0, self.height() - 22, self.width(), 18), Qt.AlignmentFlag.AlignCenter, self.title.upper())


class VehicleSilhouette(QWidget):
    """Vector sports-sedan profile with subtle electric-blue underglow."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(260, 130)
        self.setMaximumHeight(150)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        sx, sy = self.width() / 320, self.height() / 150
        p.save()
        p.scale(sx, sy)
        p.setPen(QPen(QColor(42, 157, 236, 38), 1))
        p.setBrush(QColor(42, 157, 236, 15))
        p.drawEllipse(QRectF(30, 108, 260, 21))
        body = QPainterPath()
        body.moveTo(23, 101)
        body.cubicTo(31, 91, 49, 86, 68, 84)
        body.lineTo(96, 57)
        body.cubicTo(108, 46, 121, 41, 144, 40)
        body.lineTo(206, 43)
        body.cubicTo(224, 45, 235, 54, 250, 73)
        body.lineTo(282, 83)
        body.cubicTo(294, 87, 301, 94, 304, 102)
        body.lineTo(298, 108)
        body.lineTo(22, 108)
        body.closeSubpath()
        p.setPen(QPen(QColor("#3BAAFF"), 2.2))
        p.setBrush(QColor("#173149"))
        p.drawPath(body)
        glass = QPainterPath()
        glass.moveTo(105, 57)
        glass.lineTo(119, 46)
        glass.cubicTo(125, 43, 135, 43, 145, 43)
        glass.lineTo(166, 44)
        glass.lineTo(166, 69)
        glass.lineTo(94, 69)
        glass.closeSubpath()
        glass.moveTo(173, 44)
        glass.lineTo(204, 46)
        glass.cubicTo(218, 48, 225, 57, 235, 69)
        glass.lineTo(173, 69)
        glass.closeSubpath()
        p.setPen(QPen(QColor("#50B7FF"), 1.2))
        p.setBrush(QColor("#10212F"))
        p.drawPath(glass)
        p.setPen(QPen(QColor("#18232E"), 5))
        p.setBrush(QColor("#0C1118"))
        p.drawEllipse(QRectF(66, 91, 39, 39))
        p.drawEllipse(QRectF(227, 91, 39, 39))
        p.setPen(QPen(QColor("#70C6FF"), 2))
        p.setBrush(QColor("#1B2B3B"))
        p.drawEllipse(QRectF(75, 100, 21, 21))
        p.drawEllipse(QRectF(236, 100, 21, 21))
        p.setPen(QPen(QColor("#8CD3FF"), 2.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(276, 87, 294, 92)
        p.setPen(QPen(QColor("#EAAF4A"), 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(28, 91, 39, 89)
        p.restore()


class SectionTitle(QWidget):
    def __init__(self, title: str, subtitle: str = "", parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)
        label = QLabel(title)
        label.setObjectName("sectionTitle")
        layout.addWidget(label)
        if subtitle:
            sub = QLabel(subtitle)
            sub.setObjectName("smallMuted")
            layout.addWidget(sub)
