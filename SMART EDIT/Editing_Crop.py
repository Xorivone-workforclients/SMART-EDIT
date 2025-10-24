import sys
import os
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QFileDialog, QLabel, QPushButton, QVBoxLayout,
    QWidget, QHBoxLayout, QMessageBox, QSizePolicy, QScrollArea
)
from PyQt5.QtGui import (
    QPixmap, QTransform, QPainter, QColor, QPen, QCursor, 
    QPainterPath, QBrush
)
from PyQt5.QtCore import Qt, QRect, QPoint, QSize, QRectF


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
        self.drawing = False
        self.drag_handle = None
        self.crop_rect = QRect()
        self.original_pixmap = None
        self.handle_size = 12
        self.cursor_changed = False
        self.overlay_label = None

        # Main container
        self.container = QWidget()
        self.setCentralWidget(self.container)

        # Main layout
        self.main_layout = QVBoxLayout(self.container)
        self.main_layout.setContentsMargins(10, 10, 10, 10)
        self.main_layout.setSpacing(10)

        # Button layout
        self.button_layout = QHBoxLayout()
        self.button_layout.setSpacing(5)

        # Buttons
        self.open_files_btn = QPushButton("Open Pictures")
        self.prev_btn = QPushButton("Previous")
        self.next_btn = QPushButton("Next")
        self.zoom_in_btn = QPushButton("Zoom In")
        self.zoom_out_btn = QPushButton("Zoom Out")
        self.rotate_btn = QPushButton("Rotate")
        self.crop_btn = QPushButton("Crop")
        self.save_btn = QPushButton("Save")
        self.save_btn.setEnabled(False)

        # Add buttons to layout
        buttons = [
            self.open_files_btn, self.prev_btn, self.next_btn,
            self.zoom_in_btn, self.zoom_out_btn, self.rotate_btn,
            self.crop_btn, self.save_btn
        ]
        for btn in buttons:
            self.button_layout.addWidget(btn)
            btn.setFixedHeight(30)

        # Scroll area for image
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setAlignment(Qt.AlignCenter)
        
        # Image container
        self.image_container = QWidget()
        self.image_container.setStyleSheet("background-color: black;")
        self.image_layout = QVBoxLayout(self.image_container)
        self.image_layout.setContentsMargins(0, 0, 0, 0)
        
        self.image_label = QLabel("No Image Loaded")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setStyleSheet("color: white;")
        self.image_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.image_layout.addWidget(self.image_label)
        
        self.scroll_area.setWidget(self.image_container)

        # Add widgets to main layout
        self.main_layout.addLayout(self.button_layout)
        self.main_layout.addWidget(self.scroll_area)

        # Connect buttons
        self.open_files_btn.clicked.connect(self.open_images)
        self.prev_btn.clicked.connect(self.prev_image)
        self.next_btn.clicked.connect(self.next_image)
        self.zoom_in_btn.clicked.connect(self.zoom_in)
        self.zoom_out_btn.clicked.connect(self.zoom_out)
        self.rotate_btn.clicked.connect(self.rotate_image)
        self.crop_btn.clicked.connect(self.toggle_crop_mode)
        self.save_btn.clicked.connect(self.save_image)

        # For drawing
        self.current_pixmap = None
        self.handles = []
        self.setMouseTracking(True)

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
            self.save_btn.setEnabled(False)
            self.show_image()

    def show_image(self):
        if not self.image_files:
            return

        image_path = self.image_files[self.current_index]
        self.original_pixmap = QPixmap(image_path)

        # Calculate available space for the image
        scroll_area_size = self.scroll_area.viewport().size()
        available_width = scroll_area_size.width() - 20
        available_height = scroll_area_size.height() - 20

        # Calculate initial scale to fit image
        if self.current_zoom == 1.0:  # Only auto-fit on first load
            img_ratio = self.original_pixmap.width() / self.original_pixmap.height()
            avail_ratio = available_width / available_height
            
            if img_ratio > avail_ratio:
                self.current_zoom = available_width / self.original_pixmap.width()
            else:
                self.current_zoom = available_height / self.original_pixmap.height()

        # Apply zoom
        scaled_width = int(self.original_pixmap.width() * self.current_zoom)
        scaled_height = int(self.original_pixmap.height() * self.current_zoom)
        
        scaled_pixmap = self.original_pixmap.scaled(
            scaled_width,
            scaled_height,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )

        # Apply rotation
        transform = QTransform().rotate(self.rotation_angle)
        rotated_pixmap = scaled_pixmap.transformed(transform, Qt.SmoothTransformation)

        self.current_pixmap = rotated_pixmap
        self.image_label.setPixmap(rotated_pixmap)
        self.image_label.adjustSize()
        self.setWindowTitle(f"Viewing: {os.path.basename(image_path)}")
        
        # Initialize crop rect to image size
        self.crop_rect = QRect(QPoint(0, 0), self.image_label.size())
        self.update_handles()
        
        # Update overlay if it exists
        if hasattr(self, 'overlay_label') and self.overlay_label:
            self.overlay_label.setGeometry(0, 0, self.image_label.width(), self.image_label.height())
            if self.crop_mode:
                self.update_overlay()

    def prev_image(self):
        if self.image_files:
            self.current_index = (self.current_index - 1) % len(self.image_files)
            self.reset_transformations()
            self.show_image()

    def next_image(self):
        if self.image_files:
            self.current_index = (self.current_index + 1) % len(self.image_files)
            self.reset_transformations()
            self.show_image()

    def zoom_in(self):
        self.current_zoom *= 1.2
        self.show_image()

    def zoom_out(self):
        self.current_zoom *= 0.8
        if self.current_zoom < 0.1:
            self.current_zoom = 0.1
        self.show_image()

    def rotate_image(self):
        self.rotation_angle = (self.rotation_angle + 90) % 360
        self.show_image()

    def reset_transformations(self):
        self.current_zoom = 1.0
        self.rotation_angle = 0
        self.crop_mode = False
        self.drawing = False
        self.drag_handle = None
        self.save_btn.setEnabled(False)
        if hasattr(self, 'overlay_label') and self.overlay_label:
            self.overlay_label.hide()

    def update_handles(self):
        """Update the positions of the crop rectangle handles"""
        if not self.crop_rect.isValid():
            return
            
        self.handles = [
            # Corners
            (0, self.crop_rect.topLeft(), Qt.SizeFDiagCursor),  # Top-left
            (1, self.crop_rect.topRight(), Qt.SizeBDiagCursor),  # Top-right
            (2, self.crop_rect.bottomLeft(), Qt.SizeBDiagCursor),  # Bottom-left
            (3, self.crop_rect.bottomRight(), Qt.SizeFDiagCursor),  # Bottom-right
            # Edges
            (4, QPoint(self.crop_rect.center().x(), self.crop_rect.top()), Qt.SizeVerCursor),  # Top
            (5, QPoint(self.crop_rect.center().x(), self.crop_rect.bottom()), Qt.SizeVerCursor),  # Bottom
            (6, QPoint(self.crop_rect.left(), self.crop_rect.center().y()), Qt.SizeHorCursor),  # Left
            (7, QPoint(self.crop_rect.right(), self.crop_rect.center().y()), Qt.SizeHorCursor),  # Right
            # Center (for moving)
            (8, self.crop_rect.center(), Qt.SizeAllCursor)
        ]

    def get_handle_at(self, pos):
        """Check if position is on any handle"""
        for handle in self.handles:
            handle_id, handle_pos, _ = handle
            handle_rect = QRect(
                handle_pos.x() - self.handle_size//2,
                handle_pos.y() - self.handle_size//2,
                self.handle_size,
                self.handle_size
            )
            if handle_rect.contains(pos):
                return handle
        return None

    def mousePressEvent(self, event):
        if self.crop_mode and self.image_label.underMouse():
            pos = event.pos() - self.image_label.pos()
            if event.button() == Qt.LeftButton:
                handle = self.get_handle_at(pos)
                if handle:
                    self.drawing = True
                    self.drag_handle = handle[0]
                    self.start_point = pos
                    if self.drag_handle == 8:  # Center handle for moving
                        self.drag_offset = pos - self.crop_rect.topLeft()
                elif self.crop_rect.contains(pos):
                    self.drawing = True
                    self.drag_handle = 8  # Special value for moving entire rect
                    self.start_point = pos
                    self.drag_offset = pos - self.crop_rect.topLeft()

    def mouseMoveEvent(self, event):
        if self.crop_mode and self.image_label.underMouse():
            pos = event.pos() - self.image_label.pos()
            
            # Change cursor when hovering over handles
            if not self.drawing:
                handle = self.get_handle_at(pos)
                if handle:
                    if not self.cursor_changed or self.cursor() != handle[2]:
                        self.setCursor(handle[2])
                        self.cursor_changed = True
                elif self.crop_rect.contains(pos):
                    if not self.cursor_changed or self.cursor() != Qt.SizeAllCursor:
                        self.setCursor(Qt.SizeAllCursor)
                        self.cursor_changed = True
                else:
                    if self.cursor_changed:
                        self.unsetCursor()
                        self.cursor_changed = False
            
            # Handle dragging
            if self.drawing and (event.buttons() & Qt.LeftButton):
                rect = self.crop_rect
                
                if self.drag_handle == 8:  # Moving entire rect
                    new_pos = pos - self.drag_offset
                    rect.moveTo(new_pos)
                else:
                    # Adjust the rectangle based on which handle is dragged
                    if self.drag_handle in [0, 1, 2, 3]:  # Corners
                        if self.drag_handle == 0:  # Top-left
                            rect.setTopLeft(pos)
                        elif self.drag_handle == 1:  # Top-right
                            rect.setTopRight(pos)
                        elif self.drag_handle == 2:  # Bottom-left
                            rect.setBottomLeft(pos)
                        elif self.drag_handle == 3:  # Bottom-right
                            rect.setBottomRight(pos)
                    elif self.drag_handle in [4, 5]:  # Top or bottom edge
                        if self.drag_handle == 4:  # Top edge
                            rect.setTop(pos.y())
                        else:  # Bottom edge
                            rect.setBottom(pos.y())
                    elif self.drag_handle in [6, 7]:  # Left or right edge
                        if self.drag_handle == 6:  # Left edge
                            rect.setLeft(pos.x())
                        else:  # Right edge
                            rect.setRight(pos.x())
                
                # Ensure the rectangle stays within bounds and has minimum size
                rect = rect.intersected(QRect(QPoint(0, 0), self.image_label.size()))
                if rect.width() > 10 and rect.height() > 10:
                    self.crop_rect = rect
                    self.update_handles()
                    self.update_overlay()

    def mouseReleaseEvent(self, event):
        if self.crop_mode and self.drawing and event.button() == Qt.LeftButton:
            self.drawing = False
            self.drag_handle = None
            self.save_btn.setEnabled(True)

    def toggle_crop_mode(self):
        self.crop_mode = not self.crop_mode
        if self.crop_mode:
            self.setWindowTitle("Crop Mode: ON - Drag handles to adjust")
            self.drawing = False
            # Initialize crop rect to image size
            self.crop_rect = QRect(QPoint(0, 0), self.image_label.size())
            self.update_handles()
            self.update_overlay()
        else:
            self.setWindowTitle("Crop Mode: OFF")
            self.apply_crop()
            if hasattr(self, 'overlay_label') and self.overlay_label:
                self.overlay_label.hide()

    def update_overlay(self):
        """Update the crop overlay - now keeps image visible inside crop rectangle"""
        if not self.crop_mode or not self.crop_rect.isValid() or not self.current_pixmap:
            return

        # Create a transparent pixmap the same size as the label
        overlay = QPixmap(self.image_label.size())
        overlay.fill(Qt.transparent)
        
        painter = QPainter(overlay)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Create a path for the darkened overlay (only outside the crop rectangle)
        path = QPainterPath()
        full_rect = QRectF(0, 0, self.image_label.width(), self.image_label.height())
        path.addRect(full_rect)  # Full label area
        
        # Add the crop rectangle as a hole (transparent area where image shows through)
        crop_path = QPainterPath()
        crop_rect_f = QRectF(self.crop_rect)
        crop_path.addRect(crop_rect_f)
        path = path.subtracted(crop_path)
        
        # Draw the darkened region (only outside the crop rectangle)
        painter.setPen(QPen(Qt.NoPen))
        painter.setBrush(QBrush(QColor(0, 0, 0, 100)))  # Semi-transparent black
        painter.drawPath(path)
        
        # Draw crop border (around the visible area)
        painter.setPen(QPen(QColor(255, 0, 0), 2, Qt.DashLine))
        painter.setBrush(Qt.NoBrush)
        painter.drawRect(self.crop_rect)
        
        # Draw handles (only in crop mode)
        painter.setPen(QPen(QColor(0, 0, 255), 2))
        painter.setBrush(QBrush(QColor(255, 255, 255)))
        
        for handle in self.handles:
            handle_pos = handle[1]
            adjusted_handle = QRect(
                int(handle_pos.x() - self.handle_size//2),
                int(handle_pos.y() - self.handle_size//2),
                self.handle_size,
                self.handle_size
            )
            painter.drawRect(adjusted_handle)
        
        painter.end()
        
        # Create or update the overlay label
        if not hasattr(self, 'overlay_label') or not self.overlay_label:
            self.overlay_label = QLabel(self.image_label)
            self.overlay_label.setAlignment(Qt.AlignTop | Qt.AlignLeft)
            self.overlay_label.setGeometry(0, 0, self.image_label.width(), self.image_label.height())
        
        self.overlay_label.setPixmap(overlay)
        self.overlay_label.show()

    def apply_crop(self):
        """Apply the current crop to the image"""
        if not self.image_files or self.crop_rect.isNull():
            return

        # Convert crop rectangle to original image coordinates
        transform = QTransform()
        transform.scale(self.current_zoom, self.current_zoom)
        transform.rotate(self.rotation_angle)
        
        # Invert the transformation to get coordinates in original image space
        inv_transform, ok = transform.inverted()
        if ok:
            original_rect = inv_transform.mapRect(self.crop_rect)
            original_rect = original_rect.intersected(self.original_pixmap.rect())
            
            if not original_rect.isEmpty():
                cropped = self.original_pixmap.copy(original_rect)
                self.current_pixmap = cropped
                self.image_label.setPixmap(cropped)
                self.current_zoom = 1.0  # Reset zoom after crop
                self.rotation_angle = 0  # Reset rotation after crop
                self.image_label.adjustSize()
                self.crop_mode = False
                self.update()

    def save_image(self):
        if not self.image_files or not self.current_pixmap:
            return

        default_name = os.path.splitext(os.path.basename(self.image_files[self.current_index]))[0] + "_cropped.jpg"
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Image",
            default_name,
            "JPEG (*.jpg *.jpeg);;PNG (*.png);;BMP (*.bmp)"
        )
        
        if file_path:
            if not self.current_pixmap.save(file_path):
                QMessageBox.warning(self, "Error", "Could not save image")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    viewer = PhotoViewer()
    viewer.show()
    sys.exit(app.exec_())