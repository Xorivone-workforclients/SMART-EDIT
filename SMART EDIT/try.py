import sys
import os
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QFileDialog, QLabel, QPushButton, QVBoxLayout,
    QWidget, QHBoxLayout, QMessageBox, QSizePolicy, QScrollArea, QFrame
)
from PyQt5.QtGui import (
    QPixmap, QTransform, QPainter, QColor, QPen, QCursor, 
    QPainterPath, QBrush, QFont, QIcon
)
from PyQt5.QtCore import Qt, QRect, QPoint, QSize, QRectF


class PhotoViewer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Photo Editor Pro")
        self.setGeometry(100, 100, 1200, 800)
        
        # Initialize variables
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
        self.current_pixmap = None
        self.handles = []
        
        # Create GUI
        self.init_ui()
        self.setMouseTracking(True)

    def init_ui(self):
        """Initialize the user interface"""
        # Main container
        self.container = QWidget()
        self.container.setObjectName("mainContainer")
        self.setCentralWidget(self.container)
        
        # Main layout
        self.main_layout = QVBoxLayout(self.container)
        self.main_layout.setContentsMargins(20, 20, 20, 20)
        self.main_layout.setSpacing(15)
        
        # Apply style
        self.setStyleSheet("""
            QWidget {
                font-family: 'Segoe UI';
                font-size: 12px;
            }
            #mainContainer {
                background-color: #f5f5f5;
                border-radius: 8px;
            }
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:pressed {
                background-color: #3d8b40;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
            QLabel#imageLabel {
                background-color: #333333;
                border: 1px solid #cccccc;
                border-radius: 4px;
            }
            QScrollArea {
                border: 1px solid #cccccc;
                border-radius: 4px;
                background-color: white;
            }
        """)
        
        # Create toolbar
        self.create_toolbar()
        
        # Create image display
        self.create_image_display()
        
        # Status bar
        self.status_bar = self.statusBar()
        self.status_bar.showMessage("Ready")

    def create_toolbar(self):
        """Create the toolbar with buttons"""
        toolbar_frame = QFrame()
        toolbar_frame.setFrameShape(QFrame.StyledPanel)
        toolbar_frame.setStyleSheet("""
            QFrame {
                background-color: #ffffff;
                border-radius: 6px;
                padding: 5px;
            }
        """)
        
        self.toolbar_layout = QHBoxLayout(toolbar_frame)
        self.toolbar_layout.setSpacing(10)
        self.toolbar_layout.setContentsMargins(10, 5, 10, 5)
        
        # Create buttons (without icons for simplicity)
        self.open_files_btn = QPushButton("Open")
        self.prev_btn = QPushButton("Previous")
        self.next_btn = QPushButton("Next")
        self.zoom_in_btn = QPushButton("Zoom In")
        self.zoom_out_btn = QPushButton("Zoom Out")
        self.rotate_btn = QPushButton("Rotate")
        self.crop_btn = QPushButton("Crop")
        self.save_btn = QPushButton("Save")
        self.save_btn.setEnabled(False)
        
        # Style buttons
        for btn in [self.open_files_btn, self.prev_btn, self.next_btn, 
                   self.zoom_in_btn, self.zoom_out_btn, self.rotate_btn,
                   self.crop_btn, self.save_btn]:
            btn.setFixedHeight(32)
        
        # Connect buttons
        self.open_files_btn.clicked.connect(self.open_images)
        self.prev_btn.clicked.connect(self.prev_image)
        self.next_btn.clicked.connect(self.next_image)
        self.zoom_in_btn.clicked.connect(self.zoom_in)
        self.zoom_out_btn.clicked.connect(self.zoom_out)
        self.rotate_btn.clicked.connect(self.rotate_image)
        self.crop_btn.clicked.connect(self.toggle_crop_mode)
        self.save_btn.clicked.connect(self.save_image)
        
        # Add spacer
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        
        # Add widgets to toolbar
        self.toolbar_layout.addWidget(self.open_files_btn)
        self.toolbar_layout.addWidget(self.prev_btn)
        self.toolbar_layout.addWidget(self.next_btn)
        self.toolbar_layout.addWidget(self.zoom_in_btn)
        self.toolbar_layout.addWidget(self.zoom_out_btn)
        self.toolbar_layout.addWidget(self.rotate_btn)
        self.toolbar_layout.addWidget(self.crop_btn)
        self.toolbar_layout.addWidget(self.save_btn)
        self.toolbar_layout.addWidget(spacer)
        
        self.main_layout.addWidget(toolbar_frame)

    def create_image_display(self):
        """Create the image display area"""
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setAlignment(Qt.AlignCenter)
        self.scroll_area.setFrameShape(QFrame.NoFrame)
        
        self.image_container = QWidget()
        self.image_container.setStyleSheet("background-color: #333333;")
        self.image_layout = QVBoxLayout(self.image_container)
        self.image_layout.setContentsMargins(0, 0, 0, 0)
        
        self.image_label = QLabel("No Image Loaded")
        self.image_label.setObjectName("imageLabel")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setStyleSheet("""
            QLabel {
                color: white;
                font-size: 14px;
            }
        """)
        self.image_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.image_layout.addWidget(self.image_label)
        
        self.scroll_area.setWidget(self.image_container)
        self.main_layout.addWidget(self.scroll_area)

    # All the functional methods from the original implementation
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

        # Calculate available space
        scroll_area_size = self.scroll_area.viewport().size()
        available_width = scroll_area_size.width() - 20
        available_height = scroll_area_size.height() - 20

        # Auto-fit on first load
        if self.current_zoom == 1.0:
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
        self.status_bar.showMessage(f"Loaded: {os.path.basename(image_path)}")
        
        # Initialize crop rect
        self.crop_rect = QRect(QPoint(0, 0), self.image_label.size())
        self.update_handles()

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

    def update_handles(self):
        """Update crop rectangle handles"""
        if not self.crop_rect.isValid():
            return
            
        self.handles = [
            (0, self.crop_rect.topLeft(), Qt.SizeFDiagCursor),
            (1, self.crop_rect.topRight(), Qt.SizeBDiagCursor),
            (2, self.crop_rect.bottomLeft(), Qt.SizeBDiagCursor),
            (3, self.crop_rect.bottomRight(), Qt.SizeFDiagCursor),
            (4, QPoint(self.crop_rect.center().x(), self.crop_rect.top()), Qt.SizeVerCursor),
            (5, QPoint(self.crop_rect.center().x(), self.crop_rect.bottom()), Qt.SizeVerCursor),
            (6, QPoint(self.crop_rect.left(), self.crop_rect.center().y()), Qt.SizeHorCursor),
            (7, QPoint(self.crop_rect.right(), self.crop_rect.center().y()), Qt.SizeHorCursor),
            (8, self.crop_rect.center(), Qt.SizeAllCursor)
        ]

    def get_handle_at(self, pos):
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
                    if self.drag_handle == 8:
                        self.drag_offset = pos - self.crop_rect.topLeft()
                elif self.crop_rect.contains(pos):
                    self.drawing = True
                    self.drag_handle = 8
                    self.start_point = pos
                    self.drag_offset = pos - self.crop_rect.topLeft()

    def mouseMoveEvent(self, event):
        if self.crop_mode and self.image_label.underMouse():
            pos = event.pos() - self.image_label.pos()
            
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
            
            if self.drawing and (event.buttons() & Qt.LeftButton):
                rect = self.crop_rect
                
                if self.drag_handle == 8:
                    new_pos = pos - self.drag_offset
                    rect.moveTo(new_pos)
                else:
                    if self.drag_handle in [0, 1, 2, 3]:
                        if self.drag_handle == 0:
                            rect.setTopLeft(pos)
                        elif self.drag_handle == 1:
                            rect.setTopRight(pos)
                        elif self.drag_handle == 2:
                            rect.setBottomLeft(pos)
                        elif self.drag_handle == 3:
                            rect.setBottomRight(pos)
                    elif self.drag_handle in [4, 5]:
                        if self.drag_handle == 4:
                            rect.setTop(pos.y())
                        else:
                            rect.setBottom(pos.y())
                    elif self.drag_handle in [6, 7]:
                        if self.drag_handle == 6:
                            rect.setLeft(pos.x())
                        else:
                            rect.setRight(pos.x())
                
                rect = rect.intersected(QRect(QPoint(0, 0), self.image_label.size()))
                if rect.width() > 10 and rect.height() > 10:
                    self.crop_rect = rect
                    self.update_handles()
                    self.update()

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
            self.crop_rect = QRect(QPoint(0, 0), self.image_label.size())
            self.update_handles()
        else:
            self.setWindowTitle("Photo Editor Pro")
            self.apply_crop()
        self.update()

    def apply_crop(self):
        if not self.image_files or self.crop_rect.isNull():
            return

        transform = QTransform()
        transform.scale(self.current_zoom, self.current_zoom)
        transform.rotate(self.rotation_angle)
        
        inv_transform, ok = transform.inverted()
        if ok:
            original_rect = inv_transform.mapRect(self.crop_rect)
            original_rect = original_rect.intersected(self.original_pixmap.rect())
            
            if not original_rect.isEmpty():
                cropped = self.original_pixmap.copy(original_rect)
                self.current_pixmap = cropped
                self.image_label.setPixmap(cropped)
                self.current_zoom = 1.0
                self.rotation_angle = 0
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
            else:
                self.status_bar.showMessage(f"Saved: {os.path.basename(file_path)}")

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.crop_mode and not self.crop_rect.isNull():
            painter = QPainter(self)
            
            label_pos = self.image_label.mapTo(self, QPoint(0, 0))
            adjusted_rect = self.crop_rect.translated(label_pos)
            
            path = QPainterPath()
            full_rect = QRectF(0, 0, self.width(), self.height())
            path.addRect(full_rect)
            
            crop_path = QPainterPath()
            crop_rect_f = QRectF(adjusted_rect)
            crop_path.addRect(crop_rect_f)
            path = path.subtracted(crop_path)
            
            painter.setPen(QPen(Qt.NoPen))
            painter.setBrush(QBrush(QColor(0, 0, 0, 100)))
            painter.drawPath(path)
            
            painter.setPen(QPen(QColor(255, 0, 0), 2, Qt.DashLine))
            painter.setBrush(Qt.NoBrush)
            painter.drawRect(adjusted_rect)
            
            painter.setPen(QPen(QColor(0, 0, 255), 2))
            painter.setBrush(QBrush(QColor(255, 255, 255)))
            
            for handle in self.handles:
                handle_pos = handle[1]
                adjusted_handle = QRect(
                    int(handle_pos.x() - self.handle_size//2 + label_pos.x()),
                    int(handle_pos.y() - self.handle_size//2 + label_pos.y()),
                    self.handle_size,
                    self.handle_size
                )
                painter.drawRect(adjusted_handle)
            
            painter.end()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    # Set palette for consistent dark/light mode
    palette = app.palette()
    palette.setColor(palette.Window, QColor(240, 240, 240))
    palette.setColor(palette.WindowText, QColor(50, 50, 50))
    palette.setColor(palette.Base, QColor(255, 255, 255))
    palette.setColor(palette.AlternateBase, QColor(240, 240, 240))
    palette.setColor(palette.ToolTipBase, QColor(255, 255, 255))
    palette.setColor(palette.ToolTipText, QColor(50, 50, 50))
    palette.setColor(palette.Text, QColor(50, 50, 50))
    palette.setColor(palette.Button, QColor(240, 240, 240))
    palette.setColor(palette.ButtonText, QColor(50, 50, 50))
    palette.setColor(palette.BrightText, QColor(255, 255, 255))
    palette.setColor(palette.Highlight, QColor(76, 175, 80))
    palette.setColor(palette.HighlightedText, QColor(255, 255, 255))
    app.setPalette(palette)
    
    viewer = PhotoViewer()
    viewer.show()
    sys.exit(app.exec_())