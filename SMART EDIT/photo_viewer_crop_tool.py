import sys
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QLabel, QPushButton,
    QFileDialog, QVBoxLayout, QWidget, QHBoxLayout
)
from PyQt5.QtGui import QPixmap, QPainter, QPen, QImage
from PyQt5.QtCore import Qt, QRect, QPoint


class ImageLabel(QLabel):
    def __init__(self):
        super().__init__()
        self.setAlignment(Qt.AlignCenter)
        self.setMouseTracking(True)
        self.start_point = None
        self.end_point = None
        self.rubber_band = QRect()
        self.drawing = False
        self.original_pixmap = None

    def setPixmap(self, pixmap):
        super().setPixmap(pixmap)
        self.original_pixmap = pixmap

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.pixmap():
            self.start_point = event.pos()
            self.end_point = event.pos()
            self.drawing = True
            self.update()

    def mouseMoveEvent(self, event):
        if self.drawing and self.pixmap():
            self.end_point = event.pos()
            self.rubber_band = QRect(self.start_point, self.end_point).normalized()
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.drawing:
            self.drawing = False
            self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.drawing and not self.rubber_band.isNull():
            painter = QPainter(self)
            painter.setPen(QPen(Qt.red, 2, Qt.DashLine))
            painter.drawRect(self.rubber_band)

    def getCropRect(self):
        if not self.original_pixmap:
            return None

        label_size = self.size()
        pixmap_size = self.original_pixmap.size()

        scale_x = pixmap_size.width() / label_size.width()
        scale_y = pixmap_size.height() / label_size.height()

        crop_x = int(self.rubber_band.x() * scale_x)
        crop_y = int(self.rubber_band.y() * scale_y)
        crop_w = int(self.rubber_band.width() * scale_x)
        crop_h = int(self.rubber_band.height() * scale_y)

        return QRect(crop_x, crop_y, crop_w, crop_h)


class PhotoCropApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Photo Viewer and Crop Tool")
        self.setGeometry(200, 200, 900, 700)

        self.image_label = ImageLabel()
        self.image_label.setStyleSheet("background-color: lightgray")

        open_button = QPushButton("Open Image")
        open_button.clicked.connect(self.openImage)

        crop_button = QPushButton("Crop & Save")
        crop_button.clicked.connect(self.cropAndSave)

        buttons_layout = QHBoxLayout()
        buttons_layout.addWidget(open_button)
        buttons_layout.addWidget(crop_button)

        layout = QVBoxLayout()
        layout.addLayout(buttons_layout)
        layout.addWidget(self.image_label)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

    def openImage(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open Image", "", "Images (*.png *.jpg *.jpeg *.bmp)"
        )
        if file_path:
            pixmap = QPixmap(file_path)
            self.image_label.setPixmap(pixmap.scaled(
                self.image_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
            ))

    def cropAndSave(self):
        crop_rect = self.image_label.getCropRect()
        if crop_rect and self.image_label.original_pixmap:
            cropped = self.image_label.original_pixmap.copy(crop_rect)

            save_path, _ = QFileDialog.getSaveFileName(
                self, "Save Cropped Image", "", "Images (*.png *.jpg *.bmp)"
            )
            if save_path:
                cropped.save(save_path, quality=95)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = PhotoCropApp()
    window.show()
    sys.exit(app.exec_())
