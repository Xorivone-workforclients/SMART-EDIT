import sys
import os
import cv2
import numpy as np
from PyQt5.QtWidgets import (QApplication, QMainWindow, QFileDialog, QLabel, QWidget, 
                            QVBoxLayout, QHBoxLayout, QToolBar, QAction, QStatusBar,
                            QSlider, QSpinBox, QDoubleSpinBox, QDialog, QPushButton,
                            QComboBox, QColorDialog, QMessageBox, QSizePolicy)
from PyQt5.QtGui import QImage, QPixmap, QPainter, QPen, QColor, QCursor, QIcon,QPainterPath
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
        self.original_image = None  # Stores the original loaded image
        self.current_image = None   # Stores the currently edited image
        self.history = []          # Undo history stack
        self.history_index = -1     # Current position in history
        self.pencil_color = QColor(0, 0, 0)  # Current drawing color
        self.pencil_size = 3       # Pencil tool size
        self.eraser_size = 10      # Eraser tool size

    def crop(self, rect):
        if self.current_image is None:
            return False
            
        try:
            x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()
            height, width = self.current_image.shape[:2]
            
            # Validate coordinates
            x = max(0, min(x, width-1))
            y = max(0, min(y, height-1))
            w = min(w, width - x)
            h = min(h, height - y)
            
            if w <= 0 or h <= 0:
                return False
                
            self.current_image = self.current_image[y:y+h, x:x+w]
            self.add_to_history(self.current_image)
            return True
        except Exception as e:
            print(f"Crop failed: {e}")
            return False

    # In ImageViewer class
    def mouseReleaseEvent(self, event):
      if event.button() == Qt.LeftButton:
        if self.current_tool == ToolMode.CROP and self.selection_active:
            self.selection_end = event.pos()
            self.selection_active = False
            
            # Convert viewer coordinates to image coordinates
            img_start = self.viewer_to_image(self.selection_start)
            img_end = self.viewer_to_image(self.selection_end)
            
            # Create normalized rectangle
            rect = QRect(img_start, img_end).normalized()
            
            # Verify we have access to image processor with proper checks
            try:
                if (hasattr(self, 'main_window') and 
                    self.main_window is not None and 
                    hasattr(self.main_window, 'image_processor')):
                    
                    if self.main_window.image_processor.crop(rect):
                        self.main_window.update_image_display()
                        self.main_window.update_status_bar("Image cropped")
                    else:
                        self.main_window.update_status_bar("Crop failed - invalid selection")
                else:
                    QMessageBox.critical(self, "Error", "Image processing system not available")
            
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Crop operation failed: {str(e)}")
                print(f"Error during crop: {e}")
            
            finally:
                self.update()
    def load_image(self, image_path):
        """Load an image from file"""
        self.original_image = cv2.imread(image_path)
        if self.original_image is not None:
            self.current_image = self.original_image.copy()
            self.history = [self.current_image.copy()]
            self.history_index = 0
            return True
        return False

    def save_image(self, image_path):
        """Save current image to file"""
        if self.current_image is not None:
            return cv2.imwrite(image_path, self.current_image)
        return False

    def reset_image(self):
        """Reset image to original state"""
        if self.original_image is not None:
            self.current_image = self.original_image.copy()
            self.add_to_history(self.current_image)
            return True
        return False

    def add_to_history(self, image):
        """Add current state to undo history"""
        if self.history_index < len(self.history) - 1:
            self.history = self.history[:self.history_index + 1]
        
        if len(self.history) >= 20:  # Limit history to 20 steps
            self.history.pop(0)
        else:
            self.history_index += 1
        
        self.history.append(image.copy())

    def undo(self):
        """Undo last operation"""
        if self.history_index > 0:
            self.history_index -= 1
            self.current_image = self.history[self.history_index].copy()
            return True
        return False

    def redo(self):
        """Redo last undone operation"""
        if self.history_index < len(self.history) - 1:
            self.history_index += 1
            self.current_image = self.history[self.history_index].copy()
            return True
        return False

    # Add all the other ImageProcessor methods here (rotate, flip, crop, etc.)
    # ... rest of the ImageProcessor implementation ...
    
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
    
    def rotate(self, degrees):
        if self.current_image is not None:
            rows, cols = self.current_image.shape[:2]
            rotation_matrix = cv2.getRotationMatrix2D((cols/2, rows/2), degrees, 1)
            self.current_image = cv2.warpAffine(self.current_image, rotation_matrix, (cols, rows))
            self.add_to_history(self.current_image)
            return True
        return False
    
    def flip(self, horizontal=True, vertical=False):
        if self.current_image is not None:
            flip_code = 1 if horizontal and not vertical else 0 if not horizontal and vertical else -1
            self.current_image = cv2.flip(self.current_image, flip_code)
            self.add_to_history(self.current_image)
            return True
        return False
    
    def crop(self, rect):
        if self.current_image is None or rect is None or rect.isEmpty():
            return False
            
        try:
            x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()
            # Validate coordinates
            if (x < 0 or y < 0 or 
                x + w > self.current_image.shape[1] or 
                y + h > self.current_image.shape[0]):
                return False
                
            self.current_image = self.current_image[y:y+h, x:x+w]
            self.add_to_history(self.current_image)
            return True
        except Exception as e:
            print(f"Crop error: {e}")
            return False
    def resize(self, width, height):
        if self.current_image is not None:
            self.current_image = cv2.resize(self.current_image, (width, height))
            self.add_to_history(self.current_image)
            return True
        return False
    
    def apply_pencil(self, start_point, end_point):
        if self.current_image is not None:
            cv2.line(self.current_image, 
                    (start_point.x(), start_point.y()), 
                    (end_point.x(), end_point.y()),
                    (self.pencil_color.blue(), self.pencil_color.green(), self.pencil_color.red()),
                    self.pencil_size)
            return True
        return False
    
    def apply_eraser(self, start_point, end_point):
        if self.current_image is not None:
            # For eraser, we'll use the background color (white by default)
            cv2.line(self.current_image, 
                    (start_point.x(), start_point.y()), 
                    (end_point.x(), end_point.y()),
                    (255, 255, 255),
                    self.eraser_size)
            return True
        return False
    
    def apply_filter(self, filter_name):
        if self.current_image is not None:
            if filter_name == "Grayscale":
                self.current_image = cv2.cvtColor(self.current_image, cv2.COLOR_BGR2GRAY)
                self.current_image = cv2.cvtColor(self.current_image, cv2.COLOR_GRAY2BGR)
            elif filter_name == "Sepia":
                kernel = np.array([[0.272, 0.534, 0.131],
                                 [0.349, 0.686, 0.168],
                                 [0.393, 0.769, 0.189]])
                self.current_image = cv2.transform(self.current_image, kernel)
            elif filter_name == "Negative":
                self.current_image = 255 - self.current_image
            elif filter_name == "Blur":
                self.current_image = cv2.GaussianBlur(self.current_image, (15, 15), 0)
            elif filter_name == "Edge Detection":
                gray = cv2.cvtColor(self.current_image, cv2.COLOR_BGR2GRAY)
                edges = cv2.Canny(gray, 100, 200)
                self.current_image = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
            
            self.add_to_history(self.current_image)
            return True
        return False
    
    def upscale_image(self, scale_factor=2):
        if self.current_image is not None:
            # Using simple interpolation for upscaling (could be replaced with DNN super resolution)
            self.current_image = cv2.resize(self.current_image, None, fx=scale_factor, fy=scale_factor, 
                                          interpolation=cv2.INTER_CUBIC)
            self.add_to_history(self.current_image)
            return True
        return False
    
    def reduce_size(self, quality=85):
        if self.current_image is not None:
            # This is a placeholder - actual implementation would need to save/reload
            # or use proper compression techniques in memory
            self.add_to_history(self.current_image)
            return True
        return False
    
    def enhance_quality(self):
        if self.current_image is not None:
            # Simple auto contrast and brightness correction
            lab = cv2.cvtColor(self.current_image, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)
            clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
            cl = clahe.apply(l)
            limg = cv2.merge((cl, a, b))
            self.current_image = cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)
            self.add_to_history(self.current_image)
            return True
        return False
    
    def get_qimage(self):
        if self.current_image is not None:
            height, width, channel = self.current_image.shape
            bytes_per_line = 3 * width
            qimage = QImage(self.current_image.data, width, height, bytes_per_line, QImage.Format_BGR888)
            return qimage
        return None


class ImageViewer(QLabel):
   def __init__(self, main_window=None, parent=None):  # Add main_window parameter
        super().__init__(parent)
        self.main_window = main_window
        self.setAlignment(Qt.AlignCenter)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumSize(400, 300)
        self.setStyleSheet("background-color: #333;")
        
        self.zoom_factor = 1.0
        self.dragging = False
        self.last_pos = QPoint()
        self.selection_start = QPoint()
        self.selection_end = QPoint()
        self.selection_active = False
        self.drawing = False
        self.last_drawing_point = None
        self.current_tool = ToolMode.SELECT
        self.lasso_points = []
        self.pen_points = []
        
    def set_image(self, qimage):
        if qimage:
            self.original_pixmap = QPixmap.fromImage(qimage)
            self.update_display()
        else:
            self.clear()
    
    def update_display(self):
        if hasattr(self, 'original_pixmap'):
            scaled_pixmap = self.original_pixmap.scaled(
                self.original_pixmap.size() * self.zoom_factor,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            self.setPixmap(scaled_pixmap)
    
    def wheelEvent(self, event):
        modifiers = QApplication.keyboardModifiers()
        if modifiers == Qt.ControlModifier:
            # Zoom in/out with Ctrl+Mouse Wheel
            zoom_in = event.angleDelta().y() > 0
            self.zoom(1.1 if zoom_in else 0.9)
        else:
            super().wheelEvent(event)
    
    def zoom(self, factor):
        self.zoom_factor *= factor
        self.zoom_factor = max(0.1, min(self.zoom_factor, 10.0))  # Limit zoom range
        self.update_display()
        
        # Check if parent exists and has the update_status_bar method
        parent = self.parent()
        if parent and hasattr(parent, 'update_status_bar'):
            parent.update_status_bar(f"Zoom: {int(self.zoom_factor * 100)}%")
    
    def reset_zoom(self):
        self.zoom_factor = 1.0
        self.update_display()
        
        # Check if parent exists and has the update_status_bar method
        parent = self.parent()
        if parent and hasattr(parent, 'update_status_bar'):
            parent.update_status_bar(f"Zoom: {int(self.zoom_factor * 100)}%")
        else:
            # Alternative approach if parent doesn't have the method
            # You could print a debug message, update a local status, or simply pass
            print(f"Debug: Zoom reset to {int(self.zoom_factor * 100)}%")
        
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.last_pos = event.pos()
            
            if self.current_tool == ToolMode.CROP:
                self.selection_start = event.pos()
                self.selection_end = event.pos()
                self.selection_active = True
            elif self.current_tool in [ToolMode.PENCIL, ToolMode.ERASER]:
                self.drawing = True
                self.last_drawing_point = event.pos()
                parent = self.parent()
                if parent and hasattr(parent, 'image_processor') and hasattr(parent.image_processor, 'add_to_history'):
                    parent.image_processor.add_to_history(parent.image_processor.current_image)
            elif self.current_tool == ToolMode.LASSO:
                self.lasso_points = [event.pos()]
            elif self.current_tool == ToolMode.PEN:
                self.pen_points = [event.pos()]
            
            self.update()

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.LeftButton:
            if self.current_tool == ToolMode.CROP and self.selection_active:
                self.selection_end = event.pos()
                self.update()
            elif self.current_tool in [ToolMode.PENCIL, ToolMode.ERASER] and self.drawing:
                current_pos = event.pos()
                
                # Convert viewer coordinates to image coordinates
                if hasattr(self, 'viewer_to_image'):
                    img_pos1 = self.viewer_to_image(self.last_drawing_point)
                    img_pos2 = self.viewer_to_image(current_pos)
                    
                    parent = self.parent()
                    if parent and hasattr(parent, 'ImageProcessor'):
                        if self.current_tool == ToolMode.PENCIL and hasattr(parent.image_processor, 'apply_pencil'):
                            parent.image_processor.apply_pencil(img_pos1, img_pos2)
                        elif self.current_tool == ToolMode.ERASER and hasattr(parent.image_processor, 'apply_eraser'):
                            parent.image_processor.apply_eraser(img_pos1, img_pos2)
                    
                    self.last_drawing_point = current_pos
                    if parent and hasattr(parent, 'update_image_display'):
                        parent.update_image_display()
                
            elif self.current_tool == ToolMode.LASSO:
                self.lasso_points.append(event.pos())
                self.update()
            
            self.last_pos = event.pos()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            if self.current_tool == ToolMode.CROP and self.selection_active:
                self.selection_end = event.pos()
                self.selection_active = False
                
                # Convert viewer coordinates to image coordinates
                img_start = self.viewer_to_image(self.selection_start)
                img_end = self.viewer_to_image(self.selection_end)
                
                # Create normalized rectangle
                rect = QRect(img_start, img_end).normalized()
                
                # Verify we have access to image processor
                if hasattr(self.main_window, 'ImageProcessor'):
                    if self.main_window.image_processor.crop(rect):
                        self.main_window.update_image_display()
                        self.main_window.update_status_bar("Image cropped")
                    else:
                        self.main_window.update_status_bar("Crop failed - invalid selection")
                else:
                    QMessageBox.critical(self, "Error", "Image processor not available")
                
                self.update()
    
    def viewer_to_image(self, viewer_point):
        """Convert viewer coordinates to image coordinates"""
        if not hasattr(self, 'original_pixmap') or self.original_pixmap.isNull():
            return QPoint(0, 0)
        
        # Calculate the displayed pixmap position (centered)
        viewer_size = self.size()
        pixmap_size = self.pixmap().size()
        
        # Protect against division by zero
        if pixmap_size.width() == 0 or pixmap_size.height() == 0:
            return QPoint(0, 0)
        
        offset_x = max(0, (viewer_size.width() - pixmap_size.width()) / 2)
        offset_y = max(0, (viewer_size.height() - pixmap_size.height()) / 2)
        
        # Calculate the point in the displayed pixmap
        pixmap_x = viewer_point.x() - offset_x
        pixmap_y = viewer_point.y() - offset_y
        
        # Clamp to pixmap boundaries
        pixmap_x = max(0, min(pixmap_x, pixmap_size.width()))
        pixmap_y = max(0, min(pixmap_y, pixmap_size.height()))
        
        # Scale back to original image coordinates
        scale_factor = self.original_pixmap.width() / pixmap_size.width()
        return QPoint(int(pixmap_x * scale_factor), int(pixmap_y * scale_factor))
    
    def paintEvent(self, event):
        super().paintEvent(event)
        
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Draw selection rectangle for crop tool
        if self.selection_active and self.current_tool == ToolMode.CROP:
            rect = QRect(self.selection_start, self.selection_end).normalized()
            painter.setPen(QPen(Qt.white, 1, Qt.DashLine))
            painter.drawRect(rect)
            
            # Draw translucent overlay
            overlay = QImage(self.size(), QImage.Format_ARGB32)
            overlay.fill(Qt.transparent)
            overlay_painter = QPainter(overlay)
            overlay_painter.setBrush(QColor(0, 0, 0, 100))
            overlay_painter.setPen(Qt.NoPen)
            overlay_painter.drawRect(rect)
            overlay_painter.end()
            
            painter.drawImage(0, 0, overlay)
        
        # Draw lasso selection
        if len(self.lasso_points) > 1 and self.current_tool == ToolMode.LASSO:
            painter.setPen(QPen(Qt.green, 2, Qt.SolidLine))
            for i in range(len(self.lasso_points) - 1):
                painter.drawLine(self.lasso_points[i], self.lasso_points[i+1])
            
            if len(self.lasso_points) > 2:
                # Fill the polygon
                path = QPainterPath()
                path.moveTo(self.lasso_points[0])
                for point in self.lasso_points[1:]:
                    path.lineTo(point)
                
                painter.setBrush(QColor(0, 255, 0, 50))
                painter.setPen(Qt.NoPen)
                painter.drawPath(path)
        
        # Draw pen tool points
        if len(self.pen_points) > 0 and self.current_tool == ToolMode.PEN:
            painter.setPen(QPen(Qt.blue, 2, Qt.SolidLine))
            for i in range(len(self.pen_points) - 1):
                painter.drawLine(self.pen_points[i], self.pen_points[i+1])
            
            painter.setBrush(Qt.blue)
            for point in self.pen_points:
                painter.drawEllipse(point, 3, 3)


class SmartPhotoEditor(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Smart Photo Editor")
        self.setGeometry(100, 100, 1000, 700)
        
        # Initialize ImageProcessor
        self.image_processor = ImageProcessor()
        self.current_file_path = None
        
        self.init_ui()  # Initialize the user interface
    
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
        
        self.pencil_tool_action = QAction("&Pencil", self)
        self.pencil_tool_action.setCheckable(True)
        self.pencil_tool_action.setStatusTip("Pencil tool")
        self.pencil_tool_action.triggered.connect(lambda: self.set_tool_mode(ToolMode.PENCIL))
        
        self.eraser_tool_action = QAction("&Eraser", self)
        self.eraser_tool_action.setCheckable(True)
        self.eraser_tool_action.setStatusTip("Eraser tool")
        self.eraser_tool_action.triggered.connect(lambda: self.set_tool_mode(ToolMode.ERASER))
        
        self.lasso_tool_action = QAction("&Lasso", self)
        self.lasso_tool_action.setCheckable(True)
        self.lasso_tool_action.setStatusTip("Lasso selection tool")
        self.lasso_tool_action.triggered.connect(lambda: self.set_tool_mode(ToolMode.LASSO))
        
        self.pen_tool_action = QAction("&Pen", self)
        self.pen_tool_action.setCheckable(True)
        self.pen_tool_action.setStatusTip("Polygonal selection tool")
        self.pen_tool_action.triggered.connect(lambda: self.set_tool_mode(ToolMode.PEN))
        
        # Create a button group for tool actions
        self.tool_actions = [
            self.select_tool_action,
            self.crop_tool_action,
            self.pencil_tool_action,
            self.eraser_tool_action,
            self.lasso_tool_action,
            self.pen_tool_action
        ]
        
        # Filter actions
        self.grayscale_action = QAction("&Grayscale", self)
        self.grayscale_action.setStatusTip("Convert image to grayscale")
        self.grayscale_action.triggered.connect(lambda: self.apply_filter("Grayscale"))
        
        self.sepia_action = QAction("&Sepia", self)
        self.sepia_action.setStatusTip("Apply sepia filter")
        self.sepia_action.triggered.connect(lambda: self.apply_filter("Sepia"))
        
        self.negative_action = QAction("&Negative", self)
        self.negative_action.setStatusTip("Invert image colors")
        self.negative_action.triggered.connect(lambda: self.apply_filter("Negative"))
        
        self.blur_action = QAction("&Blur", self)
        self.blur_action.setStatusTip("Apply blur filter")
        self.blur_action.triggered.connect(lambda: self.apply_filter("Blur"))
        
        self.edge_detection_action = QAction("&Edge Detection", self)
        self.edge_detection_action.setStatusTip("Detect edges in the image")
        self.edge_detection_action.triggered.connect(lambda: self.apply_filter("Edge Detection"))
        
        # AI Tools actions
        self.upscale_action = QAction("&Upscale Image", self)
        self.upscale_action.setStatusTip("Upscale image using AI")
        self.upscale_action.triggered.connect(self.upscale_image)
        
        self.reduce_size_action = QAction("&Reduce Size", self)
        self.reduce_size_action.setStatusTip("Reduce image size with compression")
        self.reduce_size_action.triggered.connect(self.reduce_size)
        
        self.enhance_quality_action = QAction("&Enhance Quality", self)
        self.enhance_quality_action.setStatusTip("Automatically enhance image quality")
        self.enhance_quality_action.triggered.connect(self.enhance_quality)
        
        # Print actions
        self.print_action = QAction("&Print...", self)
        self.print_action.setShortcut("Ctrl+P")
        self.print_action.setStatusTip("Print the current image")
        self.print_action.triggered.connect(self.print_image)
        
        # Pencil settings
        self.pencil_color_action = QAction("Pencil &Color...", self)
        self.pencil_color_action.setStatusTip("Set pencil color")
        self.pencil_color_action.triggered.connect(self.set_pencil_color)
    
    def create_menus(self):
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("&File")
        file_menu.addAction(self.open_action)
        file_menu.addAction(self.save_action)
        file_menu.addAction(self.save_as_action)
        file_menu.addSeparator()
        file_menu.addAction(self.print_action)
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
        tools_menu.addAction(self.pencil_tool_action)
        tools_menu.addAction(self.eraser_tool_action)
        tools_menu.addAction(self.lasso_tool_action)
        tools_menu.addAction(self.pen_tool_action)
        tools_menu.addSeparator()
        tools_menu.addAction(self.pencil_color_action)
        
        # Filters menu
        filters_menu = menubar.addMenu("F&ilters")
        filters_menu.addAction(self.grayscale_action)
        filters_menu.addAction(self.sepia_action)
        filters_menu.addAction(self.negative_action)
        filters_menu.addAction(self.blur_action)
        filters_menu.addAction(self.edge_detection_action)
        
        # AI Tools menu
        ai_menu = menubar.addMenu("&AI Tools")
        ai_menu.addAction(self.upscale_action)
        ai_menu.addAction(self.reduce_size_action)
        ai_menu.addAction(self.enhance_quality_action)
    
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
        tools_toolbar.addAction(self.pencil_tool_action)
        tools_toolbar.addAction(self.eraser_tool_action)
        tools_toolbar.addAction(self.lasso_tool_action)
        tools_toolbar.addAction(self.pen_tool_action)
        
        # Set the select tool as default
        self.select_tool_action.setChecked(True)
    
    def create_status_bar(self):
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.update_status_bar("Ready")
    
    def create_main_widget(self):
        central_widget = QWidget()
        layout = QVBoxLayout()
        central_widget.setLayout(layout)
        
        # Create image viewer
        self.image_viewer = ImageViewer(main_window=self, parent=self)
        layout.addWidget(self.image_viewer)
        
        # Create settings panel for tools
        self.settings_panel = QWidget()
        settings_layout = QHBoxLayout()
        self.settings_panel.setLayout(settings_layout)
        
        # Pencil/eraser size controls
        self.pencil_size_label = QLabel("Pencil Size:")
        self.pencil_size_slider = QSlider(Qt.Horizontal)
        self.pencil_size_slider.setRange(1, 20)
        self.pencil_size_slider.setValue(3)
        self.pencil_size_slider.valueChanged.connect(self.update_pencil_size)
        
        self.eraser_size_label = QLabel("Eraser Size:")
        self.eraser_size_slider = QSlider(Qt.Horizontal)
        self.eraser_size_slider.setRange(1, 50)
        self.eraser_size_slider.setValue(10)
        self.eraser_size_slider.valueChanged.connect(self.update_eraser_size)
        
        settings_layout.addWidget(self.pencil_size_label)
        settings_layout.addWidget(self.pencil_size_slider)
        settings_layout.addWidget(self.eraser_size_label)
        settings_layout.addWidget(self.eraser_size_slider)
        
        layout.addWidget(self.settings_panel)
        
        self.setCentralWidget(central_widget)
    
    def update_actions(self):
        has_image = self.image_processor.current_image is not None
        
        # File actions
        self.save_action.setEnabled(has_image)
        self.save_as_action.setEnabled(has_image)
        self.print_action.setEnabled(has_image)
        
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
        
        # Filter actions
        self.grayscale_action.setEnabled(has_image)
        self.sepia_action.setEnabled(has_image)
        self.negative_action.setEnabled(has_image)
        self.blur_action.setEnabled(has_image)
        self.edge_detection_action.setEnabled(has_image)
        
        # AI Tools actions
        self.upscale_action.setEnabled(has_image)
        self.reduce_size_action.setEnabled(has_image)
        self.enhance_quality_action.setEnabled(has_image)
        
        # Settings panel visibility
        current_tool_enabled = has_image and (
            self.image_viewer.current_tool in [ToolMode.PENCIL, ToolMode.ERASER]
        )
        self.settings_panel.setVisible(current_tool_enabled)
    
    def update_status_bar(self, message):
        if hasattr(self, 'image_viewer') and hasattr(self.image_viewer, 'zoom_factor'):
            zoom_message = f"Zoom: {int(self.image_viewer.zoom_factor * 100)}%"
            self.status_bar.showMessage(f"{message} | {zoom_message}")
        else:
            self.status_bar.showMessage(message)
    
    def update_image_display(self):
        qimage = self.image_processor.get_qimage()  # Get image from ImageProcessor
        if qimage:
            self.image_viewer.set_image(qimage)  # Send to viewer
        self.update_actions()
    
    def open_image(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Open Image", "", "Image Files (*.png *.jpg *.jpeg *.bmp)")
        if file_path:
            if self.image_processor.load_image(file_path):  # Using ImageProcessor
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
        
        # Update tool action checks
        for action in self.tool_actions:
            action.setChecked(False)
        
        if mode == ToolMode.SELECT:
            self.select_tool_action.setChecked(True)
            self.image_viewer.setCursor(Qt.ArrowCursor)
        elif mode == ToolMode.CROP:
            self.crop_tool_action.setChecked(True)
            self.image_viewer.setCursor(Qt.CrossCursor)
        elif mode == ToolMode.PENCIL:
            self.pencil_tool_action.setChecked(True)
            self.image_viewer.setCursor(QCursor(QPixmap(":icons/pencil-cursor.png"), 0, 16))
        elif mode == ToolMode.ERASER:
            self.eraser_tool_action.setChecked(True)
            self.image_viewer.setCursor(QCursor(QPixmap(":icons/eraser-cursor.png"), 0, 16))
        elif mode == ToolMode.LASSO:
            self.lasso_tool_action.setChecked(True)
            self.image_viewer.setCursor(Qt.CrossCursor)
        elif mode == ToolMode.PEN:
            self.pen_tool_action.setChecked(True)
            self.image_viewer.setCursor(Qt.CrossCursor)
        
        self.update_actions()
    
    def update_pencil_size(self, size):
        self.image_processor.pencil_size = size
        self.update_status_bar(f"Pencil size set to {size}px")
    
    def update_eraser_size(self, size):
        self.image_processor.eraser_size = size
        self.update_status_bar(f"Eraser size set to {size}px")
    
    def set_pencil_color(self):
        color = QColorDialog.getColor(self.image_processor.pencil_color, self, "Select Pencil Color")
        if color.isValid():
            self.image_processor.pencil_color = color
            self.update_status_bar(f"Pencil color set to {color.name()}")
    
    def apply_filter(self, filter_name):
        if self.image_processor.apply_filter(filter_name):
            self.update_image_display()
            self.update_status_bar(f"Applied {filter_name} filter")
    
    def upscale_image(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Upscale Image")
        layout = QVBoxLayout()
        
        scale_label = QLabel("Scale Factor:")
        scale_combo = QComboBox()
        scale_combo.addItems(["2x", "3x", "4x"])
        
        ok_button = QPushButton("OK")
        ok_button.clicked.connect(dialog.accept)
        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(dialog.reject)
        
        button_layout = QHBoxLayout()
        button_layout.addWidget(ok_button)
        button_layout.addWidget(cancel_button)
        
        layout.addWidget(scale_label)
        layout.addWidget(scale_combo)
        layout.addLayout(button_layout)
        dialog.setLayout(layout)
        
        if dialog.exec_() == QDialog.Accepted:
            scale_factor = int(scale_combo.currentText()[0])
            if self.image_processor.upscale_image(scale_factor):
                self.update_image_display()
                self.update_status_bar(f"Image upscaled {scale_factor}x")
    
    def reduce_size(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Reduce Image Size")
        layout = QVBoxLayout()
        
        quality_label = QLabel("Compression Quality (0-100):")
        quality_slider = QSlider(Qt.Horizontal)
        quality_slider.setRange(0, 100)
        quality_slider.setValue(85)
        
        format_label = QLabel("Output Format:")
        format_combo = QComboBox()
        format_combo.addItems(["JPEG", "PNG"])
        
        ok_button = QPushButton("OK")
        ok_button.clicked.connect(dialog.accept)
        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(dialog.reject)
        
        button_layout = QHBoxLayout()
        button_layout.addWidget(ok_button)
        button_layout.addWidget(cancel_button)
        
        layout.addWidget(quality_label)
        layout.addWidget(quality_slider)
        layout.addWidget(format_label)
        layout.addWidget(format_combo)
        layout.addLayout(button_layout)
        dialog.setLayout(layout)
        
        if dialog.exec_() == QDialog.Accepted:
            quality = quality_slider.value()
            if self.image_processor.reduce_size(quality):
                self.update_image_display()
                self.update_status_bar(f"Image size reduced with quality {quality}")
    
    def enhance_quality(self):
        if self.image_processor.enhance_quality():
            self.update_image_display()
            self.update_status_bar("Image quality enhanced")
    
    def print_image(self):
        # This is a placeholder for actual printing functionality
        QMessageBox.information(self, "Print", "Print functionality would be implemented here")
    
    def closeEvent(self, event):
        # Add any cleanup or save prompts here
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # Set application style for modern look
    app.setStyle("Fusion")
    
    editor = SmartPhotoEditor()
    editor.show()
    
    sys.exit(app.exec_())