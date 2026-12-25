import sys, os
from PyQt6.QtGui import QImage, QPainter, QColor, QLinearGradient, QBrush, QFont, QPen, QPainterPath
from PyQt6.QtCore import Qt, QRectF
from PyQt6.QtWidgets import QApplication
from PIL import Image

def make_icon(size=256):
    img = QImage(size, size, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)

    r = size * 0.22
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, size, size), r, r)

    grad = QLinearGradient(0, 0, size, size)
    grad.setColorAt(0.0, QColor("#0ea5e9"))
    grad.setColorAt(0.55, QColor("#6366f1"))
    grad.setColorAt(1.0, QColor("#0a0e17"))
    p.fillPath(path, QBrush(grad))

    pen = QPen(QColor("#38bdf8"), size * 0.025)
    p.setPen(pen)
    p.drawPath(path)

    p.setPen(QColor("#ffffff"))
    font = QFont("Segoe UI", int(size * 0.55), QFont.Weight.Black)
    p.setFont(font)
    p.drawText(QRectF(0, 0, size, size), Qt.AlignmentFlag.AlignCenter, "J")

    p.setPen(QColor("#38bdf8"))
    font2 = QFont("Segoe UI", int(size * 0.15), QFont.Weight.Bold)
    p.setFont(font2)
    p.drawText(QRectF(size * 0.5, size * 0.68, size * 0.45, size * 0.25),
               Qt.AlignmentFlag.AlignCenter, "65")

    p.end()
    return img

def main():
    app = QApplication(sys.argv)
    base = make_icon(256)
    tmp = "_icon_base.png"
    base.save(tmp, "PNG")
    im = Image.open(tmp)
    sizes = [(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)]
    im.save("icon.ico", format="ICO", sizes=sizes)
    os.remove(tmp)
    print("✅ icon.ico создан")

if __name__ == "__main__":
    main()    main()