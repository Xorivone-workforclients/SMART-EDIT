import sys
import os
from PyQt5.QtWidgets import (QApplication, QMainWindow, QAction, QFileDialog, 
                             QLabel, QScrollArea, QWidget, QVBoxLayout, QHBoxLayout,
                             QSlider, QSpinBox, QGroupBox, QPushButton, QMessageBox,
                             QDockWidget, QToolBar)
from PyQt5.QtGui import QPixmap, QImage, QPainter, QTransform, QIcon
from PyQt5.QtCore import Qt, QSize
import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageOps


class UndoRedoStack:
    """Manages the undo/redo functionality with image history"""
    
    def __init__(self, max_history=20):
        self.max_history = max_history
        self.stack = []  # List of images in history
        self.position = -1  # Current position in history stack
    
    def push(self, image):
        """Add a new image to the history stack"""
        # If we're not at the end of the stack, remove everything after current position
        if self.position < len(self.stack) - 1:
            self.stack = self.stack[:self.position + 1]
        
        # Add the new image
        self.stack.append(image.copy())
        
        # Maintain maximum history size
        if len(self.stack) > self.max_history:
            self.stack.pop(0)
        else:
            self.position += 1
    
    def undo(self):
        """Move back one step in history"""
        if self.can_undo():
            self.position -= 1
            return self.stack[self.position].copy()
        return None
    
    def redo(self):
        """Move forward one step in history"""
        if self.can_redo():
            self.position += 1
            return self.stack[self.position].copy()
        return None
    
    def can_undo(self):
        """Check if we can undo"""
        return self.position > 0
    
    def can_redo(self):
        """Check if we can redo"""
        return self.position < len(self.stack) - 1
    
    def get_current(self):
        """Get the current image"""
        if self.position >= 0 and self.position < len(self.stack):
            return self.stack[self.position].copy()
        return None


class ImageViewer(QMainWindow):
    """Main application window for the photo editor"""
    
    def __init__(self):
        super().__init__()
        
        # Initialize variables
        self.current_image = None  # Current working image (PIL Image)
        self.displayed_pixmap = None  # Current displayed QPixmap
        self.image_path = None  # Path to the current image
        self.zoom_factor = 1.0  # Current zoom level
        self.rotation_angle = 0  # Current rotation angle
        self.history = UndoRedoStack()  # Undo/redo history
        
        # Setup UI
        self.init_ui()
    
    def init_ui(self):
        """Initialize the user interface"""
        # Set window properties
        self.setWindowTitle('Photo Editor - Phase 1')
        self.setGeometry(100, 100, 1000, 700)
        
        # Create central widget with scroll area for the image
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.setCentralWidget(self.scroll_area)
        
        # Create image display label
        self.image_label = QLabel("Open an image to begin editing")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.scroll_area.setWidget(self.image_label)
        
        # Create adjustment dock widget
        self.create_adjustment_dock()
        
        # Create menus and toolbars
        self.create_actions()
        self.create_menus()
        self.create_toolbars()
        
        # Show the window
        self.show()
    
    def create_actions(self):
        """Create actions for menus and toolbars"""
        # File actions
        self.open_action = QAction('&Open', self)
        self.open_action.setShortcut('Ctrl+O')
        self.open_action.triggered.connect(self.open_image)
        
        self.save_action = QAction('&Save', self)
        self.save_action.setShortcut('Ctrl+S')
        self.save_action.triggered.connect(self.save_image)
        self.save_action.setEnabled(False)
        
        self.save_as_action = QAction('Save &As...', self)
        self.save_as_action.setShortcut('Ctrl+Shift+S')
        self.save_as_action.triggered.connect(self.save_image_as)
        self.save_as_action.setEnabled(False)
        
        self.exit_action = QAction('E&xit', self)
        self.exit_action.setShortcut('Ctrl+Q')
        self.exit_action.triggered.connect(self.close)
        
        # Edit actions
        self.undo_action = QAction('&Undo', self)
        self.undo_action.setShortcut('Ctrl+Z')
        self.undo_action.triggered.connect(self.undo)
        self.undo_action.setEnabled(False)
        
        self.redo_action = QAction('&Redo', self)
        self.redo_action.setShortcut('Ctrl+Y')
        self.redo_action.triggered.connect(self.redo)
        self.redo_action.setEnabled(False)
        
        # View actions
        self.zoom_in_action = QAction('Zoom &In', self)
        self.zoom_in_action.setShortcut('Ctrl++')
        self.zoom_in_action.triggered.connect(self.zoom_in)
        self.zoom_in_action.setEnabled(False)
        
        self.zoom_out_action = QAction('Zoom &Out', self)
        self.zoom_out_action.setShortcut('Ctrl+-')
        self.zoom_out_action.triggered.connect(self.zoom_out)
        self.zoom_out_action.setEnabled(False)
        
        self.fit_to_window_action = QAction('&Fit to Window', self)
        self.fit_to_window_action.setShortcut('Ctrl+F')
        self.fit_to_window_action.triggered.connect(self.fit_to_window)
        self.fit_to_window_action.setEnabled(False)
        
        self.actual_size_action = QAction('&Actual Size', self)
        self.actual_size_action.setShortcut('Ctrl+0')
        self.actual_size_action.triggered.connect(self.actual_size)
        self.actual_size_action.setEnabled(False)
        
        # Transform actions
        self.rotate_cw_action = QAction('Rotate &Clockwise', self)
        self.rotate_cw_action.setShortcut('Ctrl+R')
        self.rotate_cw_action.triggered.connect(lambda: self.rotate_image(90))
        self.rotate_cw_action.setEnabled(False)
        
        self.rotate_ccw_action = QAction('Rotate &Counter-Clockwise', self)
        self.rotate_ccw_action.setShortcut('Ctrl+Shift+R')
        self.rotate_ccw_action.triggered.connect(lambda: self.rotate_image(-90))
        self.rotate_ccw_action.setEnabled(False)
        
        self.flip_horizontal_action = QAction('Flip &Horizontal', self)
        self.flip_horizontal_action.triggered.connect(lambda: self.flip_image(True, False))
        self.flip_horizontal_action.setEnabled(False)
        
        self.flip_vertical_action = QAction('Flip &Vertical', self)
        self.flip_vertical_action.triggered.connect(lambda: self.flip_image(False, True))
        self.flip_vertical_action.setEnabled(False)
        
        # Navigation actions
        self.prev_image_action = QAction('&Previous Image', self)
        self.prev_image_action.setShortcut('Left')
        self.prev_image_action.triggered.connect(self.open_previous_image)
        self.prev_image_action.setEnabled(False)
        
        self.next_image_action = QAction('&Next Image', self)
        self.next_image_action.setShortcut('Right')
        self.next_image_action.triggered.connect(self.open_next_image)
        self.next_image_action.setEnabled(False)
    
    def create_menus(self):
        """Create menu bar and menus"""
        # File menu
        file_menu = self.menuBar().addMenu('&File')
        file_menu.addAction(self.open_action)
        file_menu.addAction(self.save_action)
        file_menu.addAction(self.save_as_action)
        file_menu.addSeparator()
        file_menu.addAction(self.exit_action)
        
        # Edit menu
        edit_menu = self.menuBar().addMenu('&Edit')
        edit_menu.addAction(self.undo_action)
        edit_menu.addAction(self.redo_action)
        
        # View menu
        view_menu = self.menuBar().addMenu('&View')
        view_menu.addAction(self.zoom_in_action)
        view_menu.addAction(self.zoom_out_action)
        view_menu.addAction(self.fit_to_window_action)
        view_menu.addAction(self.actual_size_action)
        
        # Transform menu
        transform_menu = self.menuBar().addMenu('&Transform')
        transform_menu.addAction(self.rotate_cw_action)
        transform_menu.addAction(self.rotate_ccw_action)
        transform_menu.addAction(self.flip_horizontal_action)
        transform_menu.addAction(self.flip_vertical_action)
        
        # Navigation menu
        nav_menu = self.menuBar().addMenu('&Navigation')
        nav_menu.addAction(self.prev_image_action)
        nav_menu.addAction(self.next_image_action)
    
    def create_toolbars(self):
        """Create toolbars with common actions"""
        # File toolbar
        file_toolbar = self.addToolBar('File')
        file_toolbar.addAction(self.open_action)
        file_toolbar.addAction(self.save_action)
        file_toolbar.addAction(self.save_as_action)
        
        # Edit toolbar
        edit_toolbar = self.addToolBar('Edit')
        edit_toolbar.addAction(self.undo_action)
        edit_toolbar.addAction(self.redo_action)
        
        # View toolbar
        view_toolbar = self.addToolBar('View')
        view_toolbar.addAction(self.zoom_in_action)
        view_toolbar.addAction(self.zoom_out_action)
        view_toolbar.addAction(self.fit_to_window_action)
        view_toolbar.addAction(self.actual_size_action)
        
        # Transform toolbar
        transform_toolbar = self.addToolBar('Transform')
        transform_toolbar.addAction(self.rotate_cw_action)
        transform_toolbar.addAction(self.rotate_ccw_action)
        transform_toolbar.addAction(self.flip_horizontal_action)
        transform_toolbar.addAction(self.flip_vertical_action)
        
        # Navigation toolbar
        nav_toolbar = self.addToolBar('Navigation')
        nav_toolbar.addAction(self.prev_image_action)
        nav_toolbar.addAction(self.next_image_action)
    
    def create_adjustment_dock(self):
        """Create a dock widget with adjustment sliders"""
        dock = QDockWidget("Adjustments", self)
        dock.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        
        # Create the main widget and layout
        adjustments_widget = QWidget()
        layout = QVBoxLayout(adjustments_widget)
        
        # Brightness slider
        brightness_group = QGroupBox("Brightness")
        brightness_layout = QVBoxLayout()
        self.brightness_slider = QSlider(Qt.Horizontal)
        self.brightness_slider.setRange(-100, 100)
        self.brightness_slider.setValue(0)
        self.brightness_slider.valueChanged.connect(self.apply_adjustments)
        brightness_layout.addWidget(self.brightness_slider)
        brightness_group.setLayout(brightness_layout)
        layout.addWidget(brightness_group)
        
        # Contrast slider
        contrast_group = QGroupBox("Contrast")
        contrast_layout = QVBoxLayout()
        self.contrast_slider = QSlider(Qt.Horizontal)
        self.contrast_slider.setRange(-100, 100)
        self.contrast_slider.setValue(0)
        self.contrast_slider.valueChanged.connect(self.apply_adjustments)
        contrast_layout.addWidget(self.contrast_slider)
        contrast_group.setLayout(contrast_layout)
        layout.addWidget(contrast_group)
        
        # Saturation slider
        saturation_group = QGroupBox("Saturation")
        saturation_layout = QVBoxLayout()
        self.saturation_slider = QSlider(Qt.Horizontal)
        self.saturation_slider.setRange(-100, 100)
        self.saturation_slider.setValue(0)
        self.saturation_slider.valueChanged.connect(self.apply_adjustments)
        saturation_layout.addWidget(self.saturation_slider)
        saturation_group.setLayout(saturation_layout)
        layout.addWidget(saturation_group)
        
        # Crop controls
        crop_group = QGroupBox("Crop")
        crop_layout = QVBoxLayout()
        
        # Width and height inputs
        crop_width_layout = QHBoxLayout()
        crop_width_layout.addWidget(QLabel("Width:"))
        self.crop_width = QSpinBox()
        self.crop_width.setRange(1, 10000)
        crop_width_layout.addWidget(self.crop_width)
        crop_layout.addLayout(crop_width_layout)
        
        crop_height_layout = QHBoxLayout()
        crop_height_layout.addWidget(QLabel("Height:"))
        self.crop_height = QSpinBox()
        self.crop_height.setRange(1, 10000)
        crop_height_layout.addWidget(self.crop_height)
        crop_layout.addLayout(crop_height_layout)
        
        # Crop button
        crop_button = QPushButton("Apply Crop")
        crop_button.clicked.connect(self.crop_image)
        crop_layout.addWidget(crop_button)
        
        crop_group.setLayout(crop_layout)
        layout.addWidget(crop_group)
        
        # Resize controls
        resize_group = QGroupBox("Resize")
        resize_layout = QVBoxLayout()
        
        # Width and height inputs
        resize_width_layout = QHBoxLayout()
        resize_width_layout.addWidget(QLabel("Width:"))
        self.resize_width = QSpinBox()
        self.resize_width.setRange(1, 10000)
        resize_width_layout.addWidget(self.resize_width)
        resize_layout.addLayout(resize_width_layout)
        
        resize_height_layout = QHBoxLayout()
        resize_height_layout.addWidget(QLabel("Height:"))
        self.resize_height = QSpinBox()
        self.resize_height.setRange(1, 10000)
        resize_height_layout.addWidget(self.resize_height)
        resize_layout.addLayout(resize_height_layout)
        
        # Resize button
        resize_button = QPushButton("Apply Resize")
        resize_button.clicked.connect(self.resize_image)
        resize_layout.addWidget(resize_button)
        
        resize_group.setLayout(resize_layout)
        layout.addWidget(resize_group)
        
        # Add a spacer to push everything up
        layout.addStretch()
        
        # Create a reset button at the bottom
        reset_button = QPushButton("Reset All Adjustments")
        reset_button.clicked.connect(self.reset_adjustments)
        layout.addWidget(reset_button)
        
        # Add the adjustments widget to the dock
        dock.setWidget(adjustments_widget)
        self.addDockWidget(Qt.RightDockWidgetArea, dock)
    
    def open_image(self):
        """Open an image file"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, 'Open Image', '', 
            'Images (*.png *.jpg *.jpeg *.bmp);;All Files (*)'
        )
        
        if file_path:
            self.load_image(file_path)
    
    def load_image(self, file_path):
        """Load an image from the given path"""
        try:
            # Load image with PIL
            self.current_image = Image.open(file_path).convert('RGB')
            self.image_path = file_path
            
            # Reset transformation variables
            self.zoom_factor = 1.0
            self.rotation_angle = 0
            
            # Reset adjustment sliders
            self.brightness_slider.setValue(0)
            self.contrast_slider.setValue(0)
            self.saturation_slider.setValue(0)
            
            # Update crop/resize values
            self.crop_width.setValue(self.current_image.width)
            self.crop_height.setValue(self.current_image.height)
            self.resize_width.setValue(self.current_image.width)
            self.resize_height.setValue(self.current_image.height)
            
            # Clear history and add initial image
            self.history = UndoRedoStack()
            self.history.push(self.current_image)
            
            # Update the UI
            self.update_image_display()
            self.enable_image_actions(True)
            self.update_title()
            
            # Enable navigation if there are other images in the folder
            self.update_navigation_actions()
        
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Unable to open image: {str(e)}")
    
    def update_image_display(self):
        """Update the displayed image"""
        if self.current_image:
            # Convert PIL image to QPixmap
            img = self.current_image.copy()
            qim = QImage(img.tobytes(), img.width, img.height, img.width * 3, QImage.Format_RGB888)
            self.displayed_pixmap = QPixmap.fromImage(qim)
            
            # Apply zoom
            if self.zoom_factor != 1.0:
                transform = QTransform().scale(self.zoom_factor, self.zoom_factor)
                self.displayed_pixmap = self.displayed_pixmap.transformed(transform, Qt.SmoothTransformation)
            
            # Set the pixmap to the label
            self.image_label.setPixmap(self.displayed_pixmap)
            self.image_label.setAlignment(Qt.AlignCenter)
            
            # Update the window title
            self.update_title()
    
    def update_title(self):
        """Update the window title with image information"""
        if self.current_image and self.image_path:
            filename = os.path.basename(self.image_path)
            dimensions = f"{self.current_image.width}x{self.current_image.height}"
            zoom = f"{int(self.zoom_factor * 100)}%"
            self.setWindowTitle(f"Photo Editor - {filename} ({dimensions}) - {zoom}")
        else:
            self.setWindowTitle("Photo Editor - Phase 1")
    
    def enable_image_actions(self, enabled):
        """Enable or disable image-related actions"""
        self.save_action.setEnabled(enabled)
        self.save_as_action.setEnabled(enabled)
        self.zoom_in_action.setEnabled(enabled)
        self.zoom_out_action.setEnabled(enabled)
        self.fit_to_window_action.setEnabled(enabled)
        self.actual_size_action.setEnabled(enabled)
        self.rotate_cw_action.setEnabled(enabled)
        self.rotate_ccw_action.setEnabled(enabled)
        self.flip_horizontal_action.setEnabled(enabled)
        self.flip_vertical_action.setEnabled(enabled)
        
        # Update undo/redo based on history state
        self.update_undo_redo()
    
    def update_undo_redo(self):
        """Update the state of undo/redo actions"""
        if self.history:
            self.undo_action.setEnabled(self.history.can_undo())
            self.redo_action.setEnabled(self.history.can_redo())
    
    def update_navigation_actions(self):
        """Enable or disable navigation actions based on folder contents"""
        if not self.image_path:
            self.prev_image_action.setEnabled(False)
            self.next_image_action.setEnabled(False)
            return
        
        # Get the current directory
        current_dir = os.path.dirname(self.image_path)
        current_file = os.path.basename(self.image_path)
        
        # Get a list of image files in the directory
        image_extensions = ['.jpg', '.jpeg', '.png', '.bmp']
        files = [f for f in os.listdir(current_dir) if os.path.splitext(f)[1].lower() in image_extensions]
        files.sort()
        
        # Find the current image index
        try:
            current_index = files.index(current_file)
            self.prev_image_action.setEnabled(current_index > 0)
            self.next_image_action.setEnabled(current_index < len(files) - 1)
        except ValueError:
            self.prev_image_action.setEnabled(False)
            self.next_image_action.setEnabled(False)
    
    def open_previous_image(self):
        """Open the previous image in the directory"""
        if not self.image_path:
            return
        
        current_dir = os.path.dirname(self.image_path)
        current_file = os.path.basename(self.image_path)
        
        # Get a list of image files in the directory
        image_extensions = ['.jpg', '.jpeg', '.png', '.bmp']
        files = [f for f in os.listdir(current_dir) if os.path.splitext(f)[1].lower() in image_extensions]
        files.sort()
        
        try:
            current_index = files.index(current_file)
            if current_index > 0:
                prev_file = os.path.join(current_dir, files[current_index - 1])
                self.load_image(prev_file)
        except ValueError:
            pass
    
    def open_next_image(self):
        """Open the next image in the directory"""
        if not self.image_path:
            return
        
        current_dir = os.path.dirname(self.image_path)
        current_file = os.path.basename(self.image_path)
        
        # Get a list of image files in the directory
        image_extensions = ['.jpg', '.jpeg', '.png', '.bmp']
        files = [f for f in os.listdir(current_dir) if os.path.splitext(f)[1].lower() in image_extensions]
        files.sort()
        
        try:
            current_index = files.index(current_file)
            if current_index < len(files) - 1:
                next_file = os.path.join(current_dir, files[current_index + 1])
                self.load_image(next_file)
        except ValueError:
            pass
    
    def save_image(self):
        """Save the current image to its existing path"""
        if self.current_image and self.image_path:
            try:
                self.current_image.save(self.image_path)
                self.statusBar().showMessage(f"Image saved to {self.image_path}", 3000)
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Unable to save image: {str(e)}")
        else:
            self.save_image_as()
    
    def save_image_as(self):
        """Save the current image to a new path"""
        if not self.current_image:
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self, 'Save Image As', '', 
            'PNG (*.png);;JPEG (*.jpg *.jpeg);;BMP (*.bmp);;All Files (*)'
        )
        
        if file_path:
            try:
                self.current_image.save(file_path)
                self.image_path = file_path
                self.statusBar().showMessage(f"Image saved to {file_path}", 3000)
                self.update_title()
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Unable to save image: {str(e)}")
    
    def zoom_in(self):
        """Zoom in on the image"""
        if self.current_image:
            self.zoom_factor *= 1.25
            self.update_image_display()
    
    def zoom_out(self):
        """Zoom out from the image"""
        if self.current_image:
            self.zoom_factor *= 0.8
            self.update_image_display()
    
    def fit_to_window(self):
        """Scale the image to fit the window"""
        if not self.current_image:
            return
        
        # Calculate the scaling factor
        w_ratio = self.scroll_area.width() / self.current_image.width
        h_ratio = self.scroll_area.height() / self.current_image.height
        self.zoom_factor = min(w_ratio, h_ratio) * 0.95  # 95% to leave some margin
        
        self.update_image_display()
    
    def actual_size(self):
        """Reset zoom to 100%"""
        if self.current_image:
            self.zoom_factor = 1.0
            self.update_image_display()
    
    def rotate_image(self, degrees):
        """Rotate the image by the specified degrees"""
        if not self.current_image:
            return
        
        try:
            # Create a copy of the current image and rotate it
            rotated = self.current_image.rotate(degrees, expand=True)
            
            # Add to history and update
            self.current_image = rotated
            self.history.push(self.current_image)
            self.update_image_display()
            self.update_undo_redo()
            
            # Update crop/resize dimensions
            self.crop_width.setValue(self.current_image.width)
            self.crop_height.setValue(self.current_image.height)
            self.resize_width.setValue(self.current_image.width)
            self.resize_height.setValue(self.current_image.height)
        
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Unable to rotate image: {str(e)}")
    
    def flip_image(self, horizontal, vertical):
        """Flip the image horizontally and/or vertically"""
        if not self.current_image:
            return
        
        try:
            flipped = self.current_image
            
            if horizontal:
                flipped = ImageOps.mirror(flipped)
            
            if vertical:
                flipped = ImageOps.flip(flipped)
            
            # Add to history and update
            self.current_image = flipped
            self.history.push(self.current_image)
            self.update_image_display()
            self.update_undo_redo()
        
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Unable to flip image: {str(e)}")
    
    def crop_image(self):
        """Crop the image to the specified dimensions"""
        if not self.current_image:
            return
        
        try:
            width = self.crop_width.value()
            height = self.crop_height.value()
            
            # Ensure width and height are valid
            if width <= 0 or height <= 0:
                QMessageBox.critical(self, "Error", "Crop dimensions must be positive")
                return
            
            if width > self.current_image.width or height > self.current_image.height:
                QMessageBox.critical(self, "Error", "Crop dimensions cannot exceed image size")
                return
            
            # Calculate center crop coordinates
            left = (self.current_image.width - width) // 2
            top = (self.current_image.height - height) // 2
            right = left + width
            bottom = top + height
            
            # Perform the crop
            cropped = self.current_image.crop((left, top, right, bottom))
            
            # Add to history and update
            self.current_image = cropped
            self.history.push(self.current_image)
            self.update_image_display()
            self.update_undo_redo()
            
            # Update crop/resize dimensions
            self.crop_width.setValue(self.current_image.width)
            self.crop_height.setValue(self.current_image.height)
            self.resize_width.setValue(self.current_image.width)
            self.resize_height.setValue(self.current_image.height)
        
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Unable to crop image: {str(e)}")
    
    def resize_image(self):
        """Resize the image to the specified dimensions"""
        if not self.current_image:
            return
        
        try:
            width = self.resize_width.value()
            height = self.resize_height.value()
            
            # Ensure width and height are valid
            if width <= 0 or height <= 0:
                QMessageBox.critical(self, "Error", "Resize dimensions must be positive")
                return
            
            # Perform the resize
            resized = self.current_image.resize((width, height), Image.LANCZOS)
            
            # Add to history and update
            self.current_image = resized
            self.history.push(self.current_image)
            self.update_image_display()
            self.update_undo_redo()
            
            # Update crop/resize dimensions
            self.crop_width.setValue(self.current_image.width)
            self.crop_height.setValue(self.current_image.height)
        
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Unable to resize image: {str(e)}")
    
    def apply_adjustments(self):
        """Apply brightness, contrast, and saturation adjustments"""
        if not self.current_image:
            return
        
        # Get current slider values
        brightness = self.brightness_slider.value() / 100.0
        contrast = self.contrast_slider.value() / 100.0
        saturation = self.saturation_slider.value() / 100.0
        
        # Start with the original image from history
        base_image = self.history.get_current()
        if base_image is None:
            return
        
        try:
            # Apply brightness
            result = base_image.copy()
            if brightness != 0:
                enhancer = ImageEnhance.Brightness(result)
                factor = 1.0 + brightness
                result = enhancer.enhance(factor)
            
            # Apply contrast
            if contrast != 0:
                enhancer = ImageEnhance.Contrast(result)
                factor = 1.0 + contrast
                result = enhancer.enhance(factor)
            
            # Apply saturation
            if saturation != 0:
                enhancer = ImageEnhance.Color(result)
                factor = 1.0 + saturation
                result = enhancer.enhance(factor)
            
            # Update the current image and display (without pushing to history)
            self.current_image = result
            self.update_image_display()
        
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Unable to apply adjustments: {str(e)}")
    
    def reset_adjustments(self):
        """Reset all adjustment sliders to their default values"""
        self.brightness_slider.setValue(0)
        self.contrast_slider.setValue(0)
        self.saturation_slider.setValue(0)
        
        # Restore the current image from history
        if self.history:
            self.current_image = self.history.get_current()
            if self.current_image:
                self.update_image_display()
    
    def undo(self):
        """Undo the last operation"""
        if not self.history.can_undo():
            return
        
        # Get the previous image from history
        previous = self.history.undo()
        if previous:
            self.current_image = previous
            
            # Reset adjustment sliders
            self.brightness_slider.setValue(0)
            self.contrast_slider.setValue(0)
            self.saturation_slider.setValue(0)
            
            # Update UI
            self.update_image_display()
            self.update_undo_redo()
            
            # Update crop/resize dimensions
            self.crop_width.setValue(self.current_image.width)
            self.crop_height.setValue(self.current_image.height)
            self.resize_width.setValue(self.current_image.width)
            self.resize_height.setValue(self.current_image.height)
    
    def redo(self):
        """Redo the last undone operation"""
        if not self.history.can_redo():
            return
        
        # Get the next image from history
        next_image = self.history.redo()
        if next_image:
            self.current_image = next_image
            
            # Reset adjustment sliders
            self.brightness_slider.setValue(0)
            self.contrast_slider.setValue(0)
            self.saturation_slider.setValue(0)
            
            # Update UI
            self.update_image_display()
            self.update_undo_redo()
            
            # Update crop/resize dimensions
            self.crop_width.setValue(self.current_image.width)
            self.crop_height.setValue(self.current_image.height)
            self.resize_width.setValue(self.current_image.width)
            self.resize_height.setValue(self.current_image.height)


def main():
    """Main application entry point"""
    app = QApplication(sys.argv)
    viewer = ImageViewer()
    viewer.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()