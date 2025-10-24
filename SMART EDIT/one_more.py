import sys
import os
import cv2
import numpy as np
from PyQt5.QtWidgets import (QApplication, QMainWindow, QFileDialog, QLabel, QWidget, 
                            QVBoxLayout, QHBoxLayout, QToolBar, QAction, QStatusBar,
                            QSlider, QSpinBox, QDoubleSpinBox, QDialog, QPushButton,
                            QComboBox, QColorDialog, QMessageBox, QSizePolicy)
from PyQt5.QtGui import (QImage, QPixmap, QPainter, QPen, QColor, QCursor, QIcon,
                        QPainterPath)
from PyQt5.QtCore import Qt, QPoint, QRect, QSize, QEvent
from enum import Enum, auto

class ToolMode(Enum):
    SELECT = auto()
    CROP = auto()
    PENCIL = auto()
    ERASER = auto()
    LASSO = auto()
    MAGNETIC_LASSO = auto()
    PEN = auto()

class ImageProcessor:
    def __init__(self):
        self.original_image = None
        self.current_image = None
        self.history = []
        self.history_index = -1
        self.pencil_color = QColor(0, 0, 0)
        self.pencil_size = 3
        self.eraser_size = 10

    def load_image(self, image_path):
        self.original_image = cv2.imread(image_path)
        if self.original_image is not None:
            self.current_image = self.original_image.copy()
            self.history = [self.current_image.copy()]
            self.history_index = 0
            return True
        return False

    def save_image(self, image_path):
        if self.current_image is not None:
            return cv2.imwrite(image_path, self.current_image)
        return False

    def reset_image(self):
        if self.original_image is not None:
            self.current_image = self.original_image.copy()
            self.add_to_history(self.current_image)
            return True
        return False

    def add_to_history(self, image):
        if self.history_index < len(self.history) - 1:
            self.history = self.history[:self.history_index + 1]
        
        if len(self.history) >= 20:
            self.history.pop(0)
        else:
            self.history_index += 1
        
        self.history.append(image.copy())

    def undo(self):
        if self.history_index > 0:
            self.history_index -= 1
            self.current_image = self.history[self.history_index].copy()
            return True
        return False

    def redo(self):
        if self.history_index < len(self.history) - 1:
            self.history_index += 1
            self.current_image = self.history[self.history_index].copy()
            return True
        return False

    def crop(self, rect):
        if self.current_image is None:
            return False
            
        try:
            height, width = self.current_image.shape[:2]
            x = max(0, min(rect.x(), width - 1))
            y = max(0, min(rect.y(), height - 1))
            w = min(rect.width(), width - x)
            h = min(rect.height(), height - y)
            
            if w <= 0 or h <= 0:
                return False
                
            self.current_image = self.current_image[y:y+h, x:x+w]
            self.add_to_history(self.current_image)
            return True
            
        except Exception as e:
            print(f"Crop error: {e}")
            return False

    def get_qimage(self):
        if self.current_image is not None:
            height, width, channel = self.current_image.shape
            bytes_per_line = 3 * width
            qimage = QImage(self.current_image.data, width, height, bytes_per_line, QImage.Format_BGR888)
            return qimage
        return None

class ImageViewer(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.main_window = parent
        self.setAlignment(Qt.AlignCenter)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumSize(400, 300)
        self.setStyleSheet("background-color: #333;")
        
        self.zoom_factor = 1.0
        self.selection_start = QPoint()
        self.selection_end = QPoint()
        self.selection_active = False
        self.current_tool = ToolMode.SELECT

    def set_image(self, qimage):
        if qimage:
            self.original_pixmap = QPixmap.fromImage(qimage)
            self.update_display()

    def update_display(self):
        if hasattr(self, 'original_pixmap'):
            scaled_pixmap = self.original_pixmap.scaled(
                self.original_pixmap.size() * self.zoom_factor,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            self.setPixmap(scaled_pixmap)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.current_tool == ToolMode.CROP:
            self.selection_start = event.pos()
            self.selection_end = event.pos()
            self.selection_active = True
            self.update()

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.LeftButton and self.selection_active:
            self.selection_end = event.pos()
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.selection_active:
            self.selection_end = event.pos()
            self.selection_active = False
            
            rect = QRect(self.selection_start, self.selection_end).normalized()
            
            if rect.width() > 10 and rect.height() > 10:
                img_start = self.viewer_to_image(self.selection_start)
                img_end = self.viewer_to_image(self.selection_end)
                crop_rect = QRect(img_start, img_end).normalized()
                
                if hasattr(self.main_window, 'image_processor'):
                    if self.main_window.image_processor.crop(crop_rect):
                        self.main_window.update_image_display()
                        self.main_window.update_status_bar("Image cropped")
                    else:
                        self.main_window.update_status_bar("Crop failed")
            
            self.update()

    def viewer_to_image(self, viewer_point):
        if not hasattr(self, 'original_pixmap'):
            return QPoint()
        
        viewer_size = self.size()
        pixmap_size = self.pixmap().size()
        offset_x = (viewer_size.width() - pixmap_size.width()) / 2
        offset_y = (viewer_size.height() - pixmap_size.height()) / 2
        
        pixmap_point = QPoint(viewer_point.x() - offset_x, viewer_point.y() - offset_y)
        
        scale_factor = self.original_pixmap.width() / pixmap_size.width()
        image_point = QPoint(
            int(pixmap_point.x() * scale_factor),
            int(pixmap_point.y() * scale_factor)
        )
        
        return image_point

    def paintEvent(self, event):
        super().paintEvent(event)
        
        if self.selection_active and self.current_tool == ToolMode.CROP:
            painter = QPainter(self)
            painter.setPen(QPen(Qt.white, 1, Qt.DashLine))
            
            rect = QRect(self.selection_start, self.selection_end).normalized()
            painter.drawRect(rect)
            
            overlay = QImage(self.size(), QImage.Format_ARGB32)
            overlay.fill(Qt.transparent)
            overlay_painter = QPainter(overlay)
            overlay_painter.setBrush(QColor(0, 0, 0, 100))
            overlay_painter.setPen(Qt.NoPen)
            overlay_painter.drawRect(rect)
            overlay_painter.end()
            
            painter.drawImage(0, 0, overlay)

class SmartPhotoEditor(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Smart Photo Editor")
        self.setGeometry(100, 100, 1000, 700)
        
        self.image_processor = ImageProcessor()
        self.current_file_path = None
        self.init_ui()

    def init_ui(self):
        self.create_actions()
        self.create_menus()
        self.create_toolbars()
        self.create_status_bar()
        self.create_main_widget()
        self.update_actions()

    def create_actions(self):
        # File actions
        self.open_action = QAction("&Open...", self)
        self.open_action.setShortcut("Ctrl+O")
        self.open_action.setStatusTip("Open an image file")
        self.open_action.triggered.connect(self.open_image)
        
        self.save_action = QAction("&Save", self)
        self.save_action.setShortcut("Ctrl+S")
        self.save_action.setStatusTip("Save the current image")
        self.save_action.triggered.connect(self.save_image)
        
        self.save_as_action = QAction("Save &As...", self)
        self.save_as_action.setStatusTip("Save the current image with a new name")
        self.save_as_action.triggered.connect(self.save_image_as)
        
        self.exit_action = QAction("E&xit", self)
        self.exit_action.setShortcut("Ctrl+Q")
        self.exit_action.setStatusTip("Exit the application")
        self.exit_action.triggered.connect(self.close)
        
        # Edit actions
        self.undo_action = QAction("&Undo", self)
        self.undo_action.setShortcut("Ctrl+Z")
        self.undo_action.setStatusTip("Undo the last operation")
        self.undo_action.triggered.connect(self.undo)
        
        self.redo_action = QAction("&Redo", self)
        self.redo_action.setShortcut("Ctrl+Y")
        self.redo_action.setStatusTip("Redo the last undone operation")
        self.redo_action.triggered.connect(self.redo)
        
        self.reset_action = QAction("&Reset", self)
        self.reset_action.setStatusTip("Reset image to original state")
        self.reset_action.triggered.connect(self.reset_image)
        
        # View actions
        self.zoom_in_action = QAction("Zoom &In", self)
        self.zoom_in_action.setShortcut("Ctrl++")
        self.zoom_in_action.setStatusTip("Zoom in the image")
        self.zoom_in_action.triggered.connect(self.zoom_in)
        
        self.zoom_out_action = QAction("Zoom &Out", self)
        self.zoom_out_action.setShortcut("Ctrl+-")
        self.zoom_out_action.setStatusTip("Zoom out the image")
        self.zoom_out_action.triggered.connect(self.zoom_out)
        
        self.fit_to_window_action = QAction("&Fit to Window", self)
        self.fit_to_window_action.setShortcut("Ctrl+0")
        self.fit_to_window_action.setStatusTip("Fit image to window")
        self.fit_to_window_action.triggered.connect(self.fit_to_window)
        
        # Transform actions
        self.rotate_left_action = QAction("Rotate &Left", self)
        self.rotate_left_action.setShortcut("Ctrl+L")
        self.rotate_left_action.setStatusTip("Rotate image 90 degrees left")
        self.rotate_left_action.triggered.connect(lambda: self.rotate(-90))
        
        self.rotate_right_action = QAction("Rotate &Right", self)
        self.rotate_right_action.setShortcut("Ctrl+R")
        self.rotate_right_action.setStatusTip("Rotate image 90 degrees right")
        self.rotate_right_action.triggered.connect(lambda: self.rotate(90))
        
        self.flip_horizontal_action = QAction("Flip &Horizontal", self)
        self.flip_horizontal_action.setStatusTip("Flip image horizontally")
        self.flip_horizontal_action.triggered.connect(lambda: self.flip(horizontal=True))
        
        self.flip_vertical_action = QAction("Flip &Vertical", self)
        self.flip_vertical_action.setStatusTip("Flip image vertically")
        self.flip_vertical_action.triggered.connect(lambda: self.flip(vertical=True))
        
        # Tool actions
        self.select_tool_action = QAction("&Select", self)
        self.select_tool_action.setCheckable(True)
        self.select_tool_action.setStatusTip("Select tool")
        self.select_tool_action.triggered.connect(lambda: self.set_tool_mode(ToolMode.SELECT))
        
        self.crop_tool_action = QAction("&Crop", self)
        self.crop_tool_action.setCheckable(True)
        self.crop_tool_action.setStatusTip("Crop tool")
        self.crop_tool_action.triggered.connect(lambda: self.set_tool_mode(ToolMode.CROP))
        
        self.tool_actions = [
            self.select_tool_action,
            self.crop_tool_action
        ]
        
        # Set the select tool as default
        self.select_tool_action.setChecked(True)

    def create_menus(self):
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("&File")
        file_menu.addAction(self.open_action)
        file_menu.addAction(self.save_action)
        file_menu.addAction(self.save_as_action)
        file_menu.addSeparator()
        file_menu.addAction(self.exit_action)
        
        # Edit menu
        edit_menu = menubar.addMenu("&Edit")
        edit_menu.addAction(self.undo_action)
        edit_menu.addAction(self.redo_action)
        edit_menu.addSeparator()
        edit_menu.addAction(self.reset_action)
        
        # View menu
        view_menu = menubar.addMenu("&View")
        view_menu.addAction(self.zoom_in_action)
        view_menu.addAction(self.zoom_out_action)
        view_menu.addAction(self.fit_to_window_action)
        
        # Tools menu
        tools_menu = menubar.addMenu("&Tools")
        tools_menu.addAction(self.select_tool_action)
        tools_menu.addAction(self.crop_tool_action)

    def create_toolbars(self):
        # Main toolbar
        main_toolbar = self.addToolBar("Main")
        main_toolbar.setMovable(False)
        main_toolbar.addAction(self.open_action)
        main_toolbar.addAction(self.save_action)
        main_toolbar.addSeparator()
        main_toolbar.addAction(self.undo_action)
        main_toolbar.addAction(self.redo_action)
        main_toolbar.addSeparator()
        main_toolbar.addAction(self.zoom_in_action)
        main_toolbar.addAction(self.zoom_out_action)
        main_toolbar.addAction(self.fit_to_window_action)
        main_toolbar.addSeparator()
        main_toolbar.addAction(self.rotate_left_action)
        main_toolbar.addAction(self.rotate_right_action)
        
        # Tools toolbar
        tools_toolbar = self.addToolBar("Tools")
        tools_toolbar.setMovable(False)
        tools_toolbar.addAction(self.select_tool_action)
        tools_toolbar.addAction(self.crop_tool_action)

    def create_status_bar(self):
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.update_status_bar("Ready")

    def create_main_widget(self):
        central_widget = QWidget()
        layout = QVBoxLayout()
        central_widget.setLayout(layout)
        
        # Create image viewer
        self.image_viewer = ImageViewer(self)
        layout.addWidget(self.image_viewer)
        
        self.setCentralWidget(central_widget)

    def update_actions(self):
        has_image = self.image_processor.current_image is not None
        
        # File actions
        self.save_action.setEnabled(has_image)
        self.save_as_action.setEnabled(has_image)
        
        # Edit actions
        self.undo_action.setEnabled(has_image and self.image_processor.history_index > 0)
        self.redo_action.setEnabled(has_image and self.image_processor.history_index < len(self.image_processor.history) - 1)
        self.reset_action.setEnabled(has_image)
        
        # View actions
        self.zoom_in_action.setEnabled(has_image)
        self.zoom_out_action.setEnabled(has_image)
        self.fit_to_window_action.setEnabled(has_image)
        
        # Transform actions
        self.rotate_left_action.setEnabled(has_image)
        self.rotate_right_action.setEnabled(has_image)
        self.flip_horizontal_action.setEnabled(has_image)
        self.flip_vertical_action.setEnabled(has_image)
        
        # Tool actions
        for action in self.tool_actions:
            action.setEnabled(has_image)

    def update_status_bar(self, message):
        if hasattr(self, 'image_viewer') and hasattr(self.image_viewer, 'zoom_factor'):
            zoom_message = f"Zoom: {int(self.image_viewer.zoom_factor * 100)}%"
            self.status_bar.showMessage(f"{message} | {zoom_message}")
        else:
            self.status_bar.showMessage(message)

    def update_image_display(self):
        qimage = self.image_processor.get_qimage()
        if qimage:
            self.image_viewer.set_image(qimage)
        self.update_actions()

    def open_image(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open Image", "", 
            "Image Files (*.png *.jpg *.jpeg *.bmp);;All Files (*)"
        )
        
        if file_path:
            if self.image_processor.load_image(file_path):
                self.current_file_path = file_path
                self.update_image_display()
                self.update_status_bar(f"Loaded: {os.path.basename(file_path)}")
                self.image_viewer.reset_zoom()
            else:
                QMessageBox.warning(self, "Error", "Could not open the image file.")

    def save_image(self):
        if not hasattr(self, 'current_file_path') or not self.current_file_path:
            self.save_image_as()
        else:
            if self.image_processor.save_image(self.current_file_path):
                self.update_status_bar(f"Saved: {os.path.basename(self.current_file_path)}")
            else:
                QMessageBox.warning(self, "Error", "Could not save the image file.")

    def save_image_as(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Image", "", 
            "JPEG Image (*.jpg);;PNG Image (*.png);;All Files (*)"
        )
        
        if file_path:
            self.current_file_path = file_path
            if self.image_processor.save_image(file_path):
                self.update_status_bar(f"Saved: {os.path.basename(file_path)}")
            else:
                QMessageBox.warning(self, "Error", "Could not save the image file.")

    def undo(self):
        if self.image_processor.undo():
            self.update_image_display()
            self.update_status_bar("Undo last operation")

    def redo(self):
        if self.image_processor.redo():
            self.update_image_display()
            self.update_status_bar("Redo last operation")

    def reset_image(self):
        if self.image_processor.reset_image():
            self.update_image_display()
            self.update_status_bar("Image reset to original")

    def zoom_in(self):
        self.image_viewer.zoom(1.1)

    def zoom_out(self):
        self.image_viewer.zoom(0.9)

    def fit_to_window(self):
        self.image_viewer.reset_zoom()

    def rotate(self, degrees):
        if self.image_processor.rotate(degrees):
            self.update_image_display()
            self.update_status_bar(f"Rotated {degrees} degrees")

    def flip(self, horizontal=False, vertical=False):
        if self.image_processor.flip(horizontal, vertical):
            self.update_image_display()
            direction = "horizontally" if horizontal else "vertically"
            self.update_status_bar(f"Flipped {direction}")

    def set_tool_mode(self, mode):
        self.image_viewer.current_tool = mode
        if mode == ToolMode.CROP:
            self.image_viewer.setCursor(Qt.CrossCursor)
        else:
            self.image_viewer.setCursor(Qt.ArrowCursor)
        
        for action in self.tool_actions:
            action.setChecked(action == self.crop_tool_action if mode == ToolMode.CROP else False)
        
        self.update_actions()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    editor = SmartPhotoEditor()
    editor.show()
    sys.exit(app.exec_())