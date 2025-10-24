#!/usr/bin/env python3
# Smart Photo Editor - A complete desktop application with advanced image editing features
# Created with PyQt5, OpenCV, and NumPy

import sys
import os
import cv2
import numpy as np
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QLabel, QAction, 
                            QFileDialog, QMenu, QToolBar, QDockWidget, QVBoxLayout, 
                            QHBoxLayout, QSizePolicy, QScrollArea, QSlider, QSpinBox,
                            QPushButton, QMessageBox, QDialog, QDialogButtonBox, 
                            QFormLayout, QCheckBox, QComboBox, QColorDialog, QInputDialog,
                            QGroupBox, QRadioButton, QButtonGroup, QTabWidget)
from PyQt5.QtGui import (QPixmap, QImage, QPainter, QPen, QColor, QCursor, 
                        QMouseEvent, QPalette, QIcon, QTransform, QPolygon, QBrush)
from PyQt5.QtCore import Qt, QPoint, QRect, QSize, QBuffer, QIODevice, QRectF, QPointF, QLineF
from PyQt5.QtPrintSupport import QPrinter, QPrintDialog, QPrintPreviewDialog

class ImageProcessor:
    """Class that handles image processing operations"""
    
    @staticmethod
    def convert_cv_to_pixmap(cv_img):
        """Convert OpenCV image to QPixmap"""
        height, width, channel = cv_img.shape
        bytes_per_line = 3 * width
        # Convert BGR (OpenCV) to RGB (Qt)
        cv_img_rgb = cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB)
        q_img = QImage(cv_img_rgb.data, width, height, bytes_per_line, QImage.Format_RGB888)
        return QPixmap.fromImage(q_img)
    
    @staticmethod
    def convert_pixmap_to_cv(pixmap):
        """Convert QPixmap to OpenCV image"""
        qimg = pixmap.toImage()
        temp = QImage(qimg)
        temp = temp.convertToFormat(QImage.Format_RGB888)
        ptr = temp.bits()
        ptr.setsize(temp.byteCount())
        arr = np.array(ptr).reshape(temp.height(), temp.width(), 3)
        # Convert RGB (Qt) to BGR (OpenCV)
        return cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
    
    @staticmethod
    def rotate_image(cv_img, angle):
        """Rotate image by the given angle"""
        height, width = cv_img.shape[:2]
        center = (width // 2, height // 2)
        rotation_matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
        return cv2.warpAffine(cv_img, rotation_matrix, (width, height), flags=cv2.INTER_LINEAR)
    
    @staticmethod
    def flip_image(cv_img, flip_code):
        """Flip image horizontally or vertically"""
        return cv2.flip(cv_img, flip_code)
    
    @staticmethod
    def resize_image(cv_img, width, height):
        """Resize image to the given width and height"""
        return cv2.resize(cv_img, (width, height), interpolation=cv2.INTER_AREA)
    
    @staticmethod
    def crop_image(cv_img, rect):
        """Crop image using the provided rectangle"""
        x, y, w, h = rect
        if w > 0 and h > 0:
            return cv_img[y:y+h, x:x+w]
        return cv_img
    
    @staticmethod
    def apply_grayscale(cv_img):
        """Convert image to grayscale"""
        gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)
        return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    
    @staticmethod
    def apply_sepia(cv_img):
        """Apply sepia filter to image"""
        gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)
        normalized_gray = np.array(gray, np.float32)/255
        
        # Sepia tone color matrix coefficients
        sepia = np.array([[0.393, 0.769, 0.189],
                        [0.349, 0.686, 0.168],
                        [0.272, 0.534, 0.131]])
        
        # Apply sepia matrix coefficient to each pixel
        sepia_img = cv2.transform(np.array([normalized_gray, normalized_gray, normalized_gray]).transpose(1, 2, 0), sepia)
        
        # Clip values greater than 1.0 to 1.0
        sepia_img = np.clip(sepia_img, 0, 1)
        
        # Convert back to 8-bit integer format
        sepia_img = (sepia_img * 255).astype(np.uint8)
        return sepia_img
    
    @staticmethod
    def apply_negative(cv_img):
        """Invert image colors"""
        return cv2.bitwise_not(cv_img)
    
    @staticmethod
    def apply_blur(cv_img, kernel_size=9):
        """Apply Gaussian blur to image"""
        return cv2.GaussianBlur(cv_img, (kernel_size, kernel_size), 0)
    
    @staticmethod
    def apply_edge_detection(cv_img):
        """Apply Canny edge detection to image"""
        gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 100, 200)
        return cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
    
    @staticmethod
    def upscale_image(cv_img, scale_factor=2):
        """Upscale image using OpenCV's super resolution"""
        # Simple upscaling using bicubic interpolation as placeholder
        # In a production app, this would use a proper SR model
        h, w = cv_img.shape[:2]
        return cv2.resize(cv_img, (w*scale_factor, h*scale_factor), 
                        interpolation=cv2.INTER_CUBIC)
    
    @staticmethod
    def reduce_image_size(cv_img, quality=80):
        """Reduce image size with compression"""
        # Encode to JPEG with compression
        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
        _, encoded_img = cv2.imencode('.jpg', cv_img, encode_param)
        # Decode back to image
        return cv2.imdecode(encoded_img, cv2.IMREAD_COLOR)
    
    @staticmethod
    def enhance_image_quality(cv_img):
        """Auto-enhance image by improving contrast and brightness"""
        # Convert to LAB color space
        lab = cv2.cvtColor(cv_img, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        
        # Apply CLAHE to L-channel
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        cl = clahe.apply(l)
        
        # Merge channels
        enhanced_lab = cv2.merge((cl, a, b))
        
        # Convert back to BGR
        return cv2.cvtColor(enhanced_lab, cv2.COLOR_LAB2BGR)


class Canvas(QLabel):
    """Custom canvas widget for drawing and image display"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.setBackgroundRole(QPalette.Base)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.setScaledContents(False)
        self.setAlignment(Qt.AlignCenter)
        
        # Drawing attributes
        self.drawing = False
        self.last_point = QPoint()
        self.pen_color = QColor(Qt.black)
        self.pen_width = 5
        
        # Selection attributes
        self.selecting = False
        self.selection_start = QPoint()
        self.selection_end = QPoint()
        self.current_selection = QRect()
        
        # Tool state
        self.current_tool = "view"  # Default tool
        
        # Lasso selection points
        self.lasso_points = []
        self.magnetic_lasso_points = []
        self.pen_tool_points = []
        
        # Store original pixmap
        self.original_pixmap = QPixmap()
        self.working_pixmap = QPixmap()
        
        # For drawing on the image
        self.temp_pixmap = QPixmap()
        
        # Set default cursor
        self.setCursor(Qt.ArrowCursor)
    
    def set_image(self, pixmap):
        """Set image to display on canvas"""
        self.original_pixmap = pixmap.copy()
        self.working_pixmap = pixmap.copy()
        self.temp_pixmap = pixmap.copy()
        self.update_canvas()
    
    def update_canvas(self):
        """Update the canvas with current working pixmap"""
        self.setPixmap(self.working_pixmap)
        if self.parent.fit_to_window:
            self.parent.adjust_scroll_bar()
        self.update()
    
    def get_image(self):
        """Get current image from canvas"""
        return self.working_pixmap
    
    def set_tool(self, tool):
        """Change current tool"""
        self.current_tool = tool
        
        # Change cursor based on tool
        if tool == "pencil":
            self.setCursor(QCursor(Qt.CrossCursor))
        elif tool == "eraser":
            self.setCursor(QCursor(Qt.CrossCursor))
        elif tool in ["crop", "lasso", "magnetic_lasso", "pen"]:
            self.setCursor(QCursor(Qt.CrossCursor))
        else:
            self.setCursor(QCursor(Qt.ArrowCursor))
    
    def mousePressEvent(self, event):
        """Handle mouse press events based on current tool"""
        if self.working_pixmap.isNull():
            return
            
        if event.button() == Qt.LeftButton:
            if self.current_tool == "pencil":
                self.drawing = True
                self.last_point = self.map_to_image(event.pos())
                self.temp_pixmap = self.working_pixmap.copy()
            
            elif self.current_tool == "eraser":
                self.drawing = True
                self.last_point = self.map_to_image(event.pos())
                self.temp_pixmap = self.working_pixmap.copy()
            
            elif self.current_tool == "crop":
                self.selecting = True
                self.selection_start = self.map_to_image(event.pos())
                self.selection_end = self.selection_start
                self.temp_pixmap = self.working_pixmap.copy()
            
            elif self.current_tool == "lasso":
                if not self.selecting:
                    self.selecting = True
                    self.lasso_points = []
                pos = self.map_to_image(event.pos())
                self.lasso_points.append(pos)
                self.temp_pixmap = self.working_pixmap.copy()
                self.draw_lasso()
            
            elif self.current_tool == "magnetic_lasso":
                if not self.selecting:
                    self.selecting = True
                    self.magnetic_lasso_points = []
                pos = self.map_to_image(event.pos())
                self.magnetic_lasso_points.append(pos)
                self.temp_pixmap = self.working_pixmap.copy()
                self.draw_magnetic_lasso()
            
            elif self.current_tool == "pen":
                if not self.selecting:
                    self.selecting = True
                    self.pen_tool_points = []
                pos = self.map_to_image(event.pos())
                self.pen_tool_points.append(pos)
                self.temp_pixmap = self.working_pixmap.copy()
                self.draw_pen_tool()
    
    def mouseMoveEvent(self, event):
        """Handle mouse move events based on current tool"""
        if self.working_pixmap.isNull():
            return
            
        if (event.buttons() & Qt.LeftButton) and self.drawing and self.current_tool == "pencil":
            painter = QPainter(self.temp_pixmap)
            painter.setPen(QPen(self.pen_color, self.pen_width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            pos = self.map_to_image(event.pos())
            painter.drawLine(self.last_point, pos)
            painter.end()
            self.last_point = pos
            self.setPixmap(self.temp_pixmap)
        
        elif (event.buttons() & Qt.LeftButton) and self.drawing and self.current_tool == "eraser":
            painter = QPainter(self.temp_pixmap)
            painter.setPen(QPen(Qt.white, self.pen_width * 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            pos = self.map_to_image(event.pos())
            painter.drawLine(self.last_point, pos)
            painter.end()
            self.last_point = pos
            self.setPixmap(self.temp_pixmap)
        
        elif (event.buttons() & Qt.LeftButton) and self.selecting and self.current_tool == "crop":
            self.selection_end = self.map_to_image(event.pos())
            self.current_selection = QRect(self.selection_start, self.selection_end).normalized()
            self.draw_selection_rect()
        
        elif self.current_tool == "lasso" and self.selecting:
            pos = self.map_to_image(event.pos())
            self.lasso_points.append(pos)
            self.draw_lasso()
        
        elif self.current_tool == "magnetic_lasso" and self.selecting:
            pos = self.map_to_image(event.pos())
            # In a full implementation, we would detect edges near pos
            # For now, we just add the position directly
            self.magnetic_lasso_points.append(pos)
            self.draw_magnetic_lasso()
    
    def mouseReleaseEvent(self, event):
        """Handle mouse release events based on current tool"""
        if event.button() == Qt.LeftButton:
            if self.drawing and self.current_tool in ["pencil", "eraser"]:
                self.drawing = False
                self.working_pixmap = self.temp_pixmap.copy()
            
            elif self.selecting and self.current_tool == "crop":
                self.selecting = False
                # Apply crop will be handled by a button in the UI
            
            # For lasso, magnetic lasso, and pen tools, we don't finalize on release
            # because the user may want to add more points
    
    def mouseDoubleClickEvent(self, event):
        """Handle double-click events"""
        if event.button() == Qt.LeftButton:
            if self.current_tool in ["lasso", "magnetic_lasso", "pen"] and self.selecting:
                # Double-click to close the selection shape
                self.selecting = False
                if self.current_tool == "lasso" and len(self.lasso_points) > 2:
                    self.lasso_points.append(self.lasso_points[0])  # Close the shape
                    self.draw_lasso(finalize=True)
                elif self.current_tool == "magnetic_lasso" and len(self.magnetic_lasso_points) > 2:
                    self.magnetic_lasso_points.append(self.magnetic_lasso_points[0])
                    self.draw_magnetic_lasso(finalize=True)
                elif self.current_tool == "pen" and len(self.pen_tool_points) > 2:
                    self.pen_tool_points.append(self.pen_tool_points[0])
                    self.draw_pen_tool(finalize=True)
    
    def map_to_image(self, pos):
        """Map widget coordinates to image coordinates"""
        if self.parent.fit_to_window:
            # Calculate scale factor
            width_ratio = self.width() / self.working_pixmap.width()
            height_ratio = self.height() / self.working_pixmap.height()
            scale = min(width_ratio, height_ratio)
            
            # Calculate image offset in the widget
            offset_x = (self.width() - self.working_pixmap.width() * scale) / 2
            offset_y = (self.height() - self.working_pixmap.height() * scale) / 2
            
            # Convert mouse position to image coordinates
            image_x = int((pos.x() - offset_x) / scale)
            image_y = int((pos.y() - offset_y) / scale)
            
            # Ensure coordinates are within image bounds
            image_x = max(0, min(image_x, self.working_pixmap.width() - 1))
            image_y = max(0, min(image_y, self.working_pixmap.height() - 1))
            
            return QPoint(image_x, image_y)
        else:
            # Direct mapping for non-scaled image
            return pos
    
    def draw_selection_rect(self):
        """Draw selection rectangle for crop tool"""
        temp = self.working_pixmap.copy()
        painter = QPainter(temp)
        painter.setPen(QPen(Qt.red, 2, Qt.DashLine))
        painter.drawRect(self.current_selection)
        painter.end()
        self.setPixmap(temp)
    
    def draw_lasso(self, finalize=False):
        """Draw lasso selection line"""
        if not self.lasso_points:
            return
            
        temp = self.working_pixmap.copy()
        painter = QPainter(temp)
        
        # Draw lasso path
        if len(self.lasso_points) > 1:
            painter.setPen(QPen(Qt.blue, 2, Qt.SolidLine))
            polygon = QPolygon()
            for point in self.lasso_points:
                polygon.append(point)
            
            if finalize:
                painter.setBrush(QBrush(QColor(0, 0, 255, 50)))  # Semi-transparent blue
                painter.drawPolygon(polygon)
            else:
                painter.drawPolyline(polygon)
        
        painter.end()
        self.setPixmap(temp)
    
    def draw_magnetic_lasso(self, finalize=False):
        """Draw magnetic lasso selection line"""
        if not self.magnetic_lasso_points:
            return
            
        temp = self.working_pixmap.copy()
        painter = QPainter(temp)
        
        # Draw magnetic lasso path
        if len(self.magnetic_lasso_points) > 1:
            painter.setPen(QPen(Qt.green, 2, Qt.SolidLine))
            polygon = QPolygon()
            for point in self.magnetic_lasso_points:
                polygon.append(point)
            
            if finalize:
                painter.setBrush(QBrush(QColor(0, 255, 0, 50)))  # Semi-transparent green
                painter.drawPolygon(polygon)
            else:
                painter.drawPolyline(polygon)
        
        painter.end()
        self.setPixmap(temp)
    
    def draw_pen_tool(self, finalize=False):
        """Draw pen tool selection path"""
        if not self.pen_tool_points:
            return
            
        temp = self.working_pixmap.copy()
        painter = QPainter(temp)
        
        # Draw pen tool path
        if len(self.pen_tool_points) > 1:
            painter.setPen(QPen(Qt.magenta, 2, Qt.SolidLine))
            polygon = QPolygon()
            for point in self.pen_tool_points:
                polygon.append(point)
            
            if finalize:
                painter.setBrush(QBrush(QColor(255, 0, 255, 50)))  # Semi-transparent magenta
                painter.drawPolygon(polygon)
            else:
                painter.drawPolyline(polygon)
                
                # Draw points at vertices
                painter.setPen(QPen(Qt.black, 1))
                painter.setBrush(QBrush(Qt.white))
                for point in self.pen_tool_points:
                    painter.drawEllipse(point, 4, 4)
        
        painter.end()
        self.setPixmap(temp)
    
    def apply_crop(self):
        """Apply crop based on current selection"""
        if not self.current_selection.isEmpty():
            # Get the selected region
            cropped = self.working_pixmap.copy(self.current_selection)
            self.working_pixmap = cropped
            self.update_canvas()
            
            # Reset selection
            self.current_selection = QRect()
            return True
        return False
    
    def apply_selection(self, tool_name):
        """Apply selection based on the specified tool"""
        if tool_name == "lasso" and len(self.lasso_points) > 2:
            # Create mask from lasso points
            mask = QPixmap(self.working_pixmap.size())
            mask.fill(Qt.black)
            
            painter = QPainter(mask)
            painter.setPen(QPen(Qt.white, 1, Qt.SolidLine))
            painter.setBrush(QBrush(Qt.white))
            
            polygon = QPolygon()
            for point in self.lasso_points:
                polygon.append(point)
            
            painter.drawPolygon(polygon)
            painter.end()
            
            # Apply mask
            result = QPixmap(self.working_pixmap.size())
            result.fill(Qt.transparent)
            
            painter = QPainter(result)
            painter.setClipRegion(mask.createMaskFromColor(Qt.white))
            painter.drawPixmap(0, 0, self.working_pixmap)
            painter.end()
            
            self.working_pixmap = result
            self.lasso_points = []
            self.update_canvas()
            return True
            
        elif tool_name == "magnetic_lasso" and len(self.magnetic_lasso_points) > 2:
            # Similar to lasso but with magnetic points
            mask = QPixmap(self.working_pixmap.size())
            mask.fill(Qt.black)
            
            painter = QPainter(mask)
            painter.setPen(QPen(Qt.white, 1, Qt.SolidLine))
            painter.setBrush(QBrush(Qt.white))
            
            polygon = QPolygon()
            for point in self.magnetic_lasso_points:
                polygon.append(point)
            
            painter.drawPolygon(polygon)
            painter.end()
            
            # Apply mask
            result = QPixmap(self.working_pixmap.size())
            result.fill(Qt.transparent)
            
            painter = QPainter(result)
            painter.setClipRegion(mask.createMaskFromColor(Qt.white))
            painter.drawPixmap(0, 0, self.working_pixmap)
            painter.end()
            
            self.working_pixmap = result
            self.magnetic_lasso_points = []
            self.update_canvas()
            return True
            
        elif tool_name == "pen" and len(self.pen_tool_points) > 2:
            # Similar to lasso but with pen points
            mask = QPixmap(self.working_pixmap.size())
            mask.fill(Qt.black)
            
            painter = QPainter(mask)
            painter.setPen(QPen(Qt.white, 1, Qt.SolidLine))
            painter.setBrush(QBrush(Qt.white))
            
            polygon = QPolygon()
            for point in self.pen_tool_points:
                polygon.append(point)
            
            painter.drawPolygon(polygon)
            painter.end()
            
            # Apply mask
            result = QPixmap(self.working_pixmap.size())
            result.fill(Qt.transparent)
            
            painter = QPainter(result)
            painter.setClipRegion(mask.createMaskFromColor(Qt.white))
            painter.drawPixmap(0, 0, self.working_pixmap)
            painter.end()
            
            self.working_pixmap = result
            self.pen_tool_points = []
            self.update_canvas()
            return True
            
        return False
    
    def set_pen_color(self, color):
        """Set the pen color for drawing"""
        self.pen_color = color
    
    def set_pen_width(self, width):
        """Set the pen width for drawing"""
        self.pen_width = width


class MainWindow(QMainWindow):
    """Main window for the Smart Photo Editor application"""
    
    def __init__(self):
        super().__init__()
        
        # State variables
        self.current_image_path = None
        self.zoom_factor = 1.0
        self.fit_to_window = True
        
        # Setup UI
        self.init_ui()
    
    def init_ui(self):
        """Initialize the user interface"""
        # Set window properties
        self.setWindowTitle("Smart Photo Editor")
        self.resize(1200, 800)
        
        # Create central widget
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        
        # Create layout
        self.main_layout = QVBoxLayout(self.central_widget)
        
        # Create scroll area for canvas
        self.scroll_area = QScrollArea()
        self.scroll_area.setBackgroundRole(QPalette.Dark)
        self.scroll_area.setWidgetResizable(True)
        self.main_layout.addWidget(self.scroll_area)
        
        # Create canvas
        self.canvas = Canvas(self)
        self.scroll_area.setWidget(self.canvas)
        
        # Create menu bar
        self.create_menu_bar()
        
        # Create status bar
        self.status_bar = self.statusBar()
        self.status_bar.showMessage("Ready")
        
        # Create toolbars
        self.create_toolbars()
        
        # Create dock widgets
        self.create_dock_widgets()
        
        # Initialize image processor
        self.image_processor = ImageProcessor()
    
    def create_menu_bar(self):
        """Create menu bar with various menus"""
        # File menu
        file_menu = self.menuBar().addMenu("&File")
        
        open_action = QAction("&Open...", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self.open_image)
        file_menu.addAction(open_action)
        
        save_action = QAction("&Save", self)
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self.save_image)
        file_menu.addAction(save_action)
        
        save_as_action = QAction("Save &As...", self)
        save_as_action.setShortcut("Ctrl+Shift+S")
        save_as_action.triggered.connect(self.save_image_as)
        file_menu.addAction(save_as_action)
        
        file_menu.addSeparator()
        
        print_action = QAction("&Print...", self)
        print_action.setShortcut("Ctrl+P")
        print_action.triggered.connect(self.print_image)
        file_menu.addAction(print_action)
        
        print_preview_action = QAction("Print Pre&view...", self)
        print_preview_action.triggered.connect(self.print_preview)
        file_menu.addAction(print_preview_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("E&xit", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Edit menu
        edit_menu = self.menuBar().addMenu("&Edit")
        
        undo_action = QAction("&Undo", self)
        undo_action.setShortcut("Ctrl+Z")
        # Implement undo functionality later
        edit_menu.addAction(undo_action)
        
        redo_action = QAction("&Redo", self)
        redo_action.setShortcut("Ctrl+Y")
        # Implement redo functionality later
        edit_menu.addAction(redo_action)
        
        edit_menu.addSeparator()
        
        crop_action = QAction("&Crop", self)
        crop_action.triggered.connect(lambda: self.set_tool("crop"))
        edit_menu.addAction(crop_action)
        
        resize_action = QAction("&Resize...", self)
        resize_action.triggered.connect(self.resize_image_dialog)
        edit_menu.addAction(resize_action)
        
        # View menu
        view_menu = self.menuBar().addMenu("&View")
        
        zoom_in_action = QAction("Zoom &In", self)
        zoom_in_action.setShortcut("Ctrl++")
        zoom_in_action.triggered.connect(self.zoom_in)
        view_menu.addAction(zoom_in_action)
        
        zoom_out_action = QAction("Zoom &Out", self)
        zoom_out_action.setShortcut("Ctrl+-")
        zoom_out_action.triggered.connect(self.zoom_out)
        view_menu.addAction(zoom_out_action)
        
        fit_to_window_action = QAction("&Fit to Window", self)
        fit_to_window_action.setShortcut("Ctrl+F")
        fit_to_window_action.setCheckable(True)
        fit_to_window_action.setChecked(self.fit_to_window)
        fit_to_window_action.triggered.connect(self.toggle_fit_to_window)
        view_menu.addAction(fit_to_window_action)
        
        # Image menu
        image_menu = self.menuBar().addMenu("&Image")
        
        rotate_left_action = QAction("Rotate &Left", self)
        rotate_left_action.triggered.connect(lambda: self.rotate_image(90))
        image_menu.addAction(rotate_left_action)
        