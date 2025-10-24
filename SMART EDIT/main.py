import sys
import os
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QFileDialog, QLabel, QPushButton, QVBoxLayout,
    QWidget, QHBoxLayout
)
from PyQt5.QtGui import QPixmap, QTransform, QPainter, QColor, QPen
from PyQt5.QtCore import Qt, QRect, QPoint


class PhotoViewer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Smart Photo Viewer with Crop")
        self.setGeometry(100, 100, 1000, 700)

        self.image_files = []
        self.current_index = 0
        self.current_zoom = 1.0
        self.rotation_angle = 0
        self.crop_mode = False
        self.start_point = QPoint()
        self.end_point = QPoint()
        self.selection_rect = QRect()

        # UI Components
        self.container = QWidget()
        self.v_layout = QVBoxLayout()
        self.h_layout = QHBoxLayout()
        self.image_label = QLabel("No Image Loaded")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setStyleSheet("background-color: black; color: white;")

        # Buttons
        self.open_files_btn = QPushButton("Open Pictures")
        self.prev_btn = QPushButton("Previous")
        self.next_btn = QPushButton("Next")
        self.zoom_in_btn = QPushButton("Zoom In")
        self.zoom_out_btn = QPushButton("Zoom Out")
        self.rotate_btn = QPushButton("Rotate")
        self.crop_btn = QPushButton("Crop")

        # Connect buttons
        self.open_files_btn.clicked.connect(self.open_images)
        self.prev_btn.clicked.connect(self.show_prev_image)
        self.next_btn.clicked.connect(self.show_next_image)
        self.zoom_in_btn.clicked.connect(self.zoom_in)
        self.zoom_out_btn.clicked.connect(self.zoom_out)
        self.rotate_btn.clicked.connect(self.rotate_image)
        self.crop_btn.clicked.connect(self.toggle_crop_mode)

        # Add buttons to layout
        self.h_layout.addWidget(self.open_files_btn)
        self.h_layout.addWidget(self.prev_btn)
        self.h_layout.addWidget(self.next_btn)
        self.h_layout.addWidget(self.zoom_in_btn)
        self.h_layout.addWidget(self.zoom_out_btn)
        self.h_layout.addWidget(self.rotate_btn)
        self.h_layout.addWidget(self.crop_btn)

        self.v_layout.addLayout(self.h_layout)
        self.v_layout.addWidget(self.image_label)
        self.container.setLayout(self.v_layout)
        self.setCentralWidget(self.container)

        # For drawing
        self.current_pixmap = None

    def open_images(self):
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Image(s)",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp *.gif)"
        )
        if files:
            self.image_files = files
            self.current_index = 0
            self.current_zoom = 1.0
            self.rotation_angle = 0
            self.crop_mode = False
            self.show_image()

    def show_image(self):
        if not self.image_files:
            return

        image_path = self.image_files[self.current_index]
        pixmap = QPixmap(image_path)

        # Apply zoom
        scaled_pixmap = pixmap.scaled(
            int(pixmap.width() * self.current_zoom),
            int(pixmap.height() * self.current_zoom),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )

        # Apply rotation
        transform = QTransform().rotate(self.rotation_angle)
        rotated_pixmap = scaled_pixmap.transformed(transform, Qt.SmoothTransformation)

        self.current_pixmap = rotated_pixmap
        self.image_label.setPixmap(rotated_pixmap)
        self.setWindowTitle(f"Viewing: {os.path.basename(image_path)}")

    def show_next_image(self):
        if self.image_files:
            self.current_index = (self.current_index + 1) % len(self.image_files)
            self.reset_transformations()
            self.show_image()

    def show_prev_image(self):
        if self.image_files:
            self.current_index = (self.current_index - 1) % len(self.image_files)
            self.reset_transformations()
            self.show_image()

    def zoom_in(self):
        self.current_zoom += 0.1
        self.show_image()

    def zoom_out(self):
        if self.current_zoom > 0.2:
            self.current_zoom -= 0.1
            self.show_image()

    def rotate_image(self):
        self.rotation_angle = (self.rotation_angle + 90) % 360
        self.show_image()

    def reset_transformations(self):
        self.current_zoom = 1.0
        self.rotation_angle = 0
        self.crop_mode = False

    def toggle_crop_mode(self):
        self.crop_mode = not self.crop_mode
        if self.crop_mode:
            self.setWindowTitle("Crop Mode: ON - Drag to select")
        else:
            self.setWindowTitle("Crop Mode: OFF")

    def mousePressEvent(self, event):
        if self.crop_mode and event.button() == Qt.LeftButton:
            self.start_point = event.pos()
            self.end_point = self.start_point
            self.update()

    def mouseMoveEvent(self, event):
        if self.crop_mode and event.buttons() & Qt.LeftButton:
            self.end_point = event.pos()
            self.update()

    def mouseReleaseEvent(self, event):
        if self.crop_mode and event.button() == Qt.LeftButton:
            self.end_point = event.pos()
            self.selection_rect = QRect(self.start_point, self.end_point).normalized()

            label_pos = self.image_label.pos()
            image_top_left = label_pos
            crop_rect = self.selection_rect.translated(-image_top_left)

            # Crop actual pixmap
            cropped = self.current_pixmap.copy(crop_rect.intersected(self.current_pixmap.rect()))
            self.current_pixmap = cropped
            self.image_label.setPixmap(cropped)
            self.crop_mode = False
            self.setWindowTitle("Cropped Successfully")

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.crop_mode and not self.start_point.isNull() and not self.end_point.isNull():
            painter = QPainter(self)
            painter.setPen(QPen(QColor("red"), 2, Qt.DashLine))
            painter.drawRect(QRect(self.start_point, self.end_point))
            painter.end()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    viewer = PhotoViewer()
    viewer.show()
    sys.exit(app.exec_())
