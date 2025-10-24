import sys
import numpy as np
import cv2
import tempfile
import win32com.client
import os
import subprocess
import shutil
import ctypes
from ctypes import wintypes
from ctypes.wintypes import HWND, LPWSTR
import time
from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import (QMainWindow, QApplication, QLabel, QFileDialog, QAction,
                             QToolBar, QVBoxLayout, QWidget, QScrollArea, QMessageBox,
                             QInputDialog, QMenu, QRubberBand, QPushButton, QHBoxLayout, 
                             QSizePolicy, QSlider, QColorDialog,QComboBox,QDialog)
from PyQt5.QtPrintSupport import QPrintDialog, QPrinter
from PyQt5.QtGui import QPixmap, QImage, QPainter, QPen, QColor,QBrush,QCursor
from PyQt5.QtCore import Qt, QPoint, QRectF, QRect, QSize, QEvent
from fpdf import FPDF
import os
import cv2
import numpy as np
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QComboBox, QPushButton, 
                            QLabel, QFileDialog, QMessageBox)
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtCore import Qt

class LayoutDialog(QDialog):
    def __init__(self, images, parent=None):
        super().__init__(parent)
        self.images = images  # List of OpenCV images
        self.combined_image = None
        self.output_path = None
        
        self.setWindowTitle("Print Layout")
        self.setMinimumSize(800, 600)
        
        self.init_ui()
        
    def init_ui(self):
        main_layout = QVBoxLayout()
        
        # Layout selection
        layout_selection = QHBoxLayout()
        layout_selection.addWidget(QLabel("Select Layout:"))
        
        self.layout_combo = QComboBox()
        self.layout_combo.addItems(["1x1", "2x2", "3x3", "4x4"])
        self.layout_combo.currentTextChanged.connect(self.update_preview)
        layout_selection.addWidget(self.layout_combo)
        
        main_layout.addLayout(layout_selection)
        
        # Preview area
        self.preview_label = QLabel()
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setStyleSheet("background-color: #f0f0f0; border: 1px solid #ccc;")
        main_layout.addWidget(self.preview_label, 1)
        
        # Button controls
        button_layout = QHBoxLayout()
        
        self.export_jpg_btn = QPushButton("Export as JPG")
        self.export_jpg_btn.clicked.connect(self.export_as_jpg)
        button_layout.addWidget(self.export_jpg_btn)
        
        self.export_pdf_btn = QPushButton("Export as PDF")
        self.export_pdf_btn.clicked.connect(self.export_as_pdf)
        button_layout.addWidget(self.export_pdf_btn)
        
        self.print_btn = QPushButton("Print")
        self.print_btn.clicked.connect(self.print_layout)
        button_layout.addWidget(self.print_btn)
        
        self.close_btn = QPushButton("Close")
        self.close_btn.clicked.connect(self.close)
        button_layout.addWidget(self.close_btn)
        
        main_layout.addLayout(button_layout)
        
        self.setLayout(main_layout)
        self.update_preview()
        
    def update_preview(self):
        layout_text = self.layout_combo.currentText()
        rows, cols = map(int, layout_text.split('x'))
        
        if not self.images:
            self.preview_label.setText("No images available for layout")
            self.export_jpg_btn.setEnabled(False)
            self.export_pdf_btn.setEnabled(False)
            self.print_btn.setEnabled(False)
            return
            
        # Create the combined image
        self.combined_image = self.create_layout(rows, cols)
        
        # Convert to QPixmap for display
        height, width, channel = self.combined_image.shape
        bytes_per_line = 3 * width
        q_img = QImage(self.combined_image.data, width, height, bytes_per_line, QImage.Format_RGB888).rgbSwapped()
        pixmap = QPixmap.fromImage(q_img)
        
        # Scale pixmap to fit preview while maintaining aspect ratio
        scaled_pixmap = pixmap.scaled(
            self.preview_label.width(), 
            self.preview_label.height(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )
        
        self.preview_label.setPixmap(scaled_pixmap)
        self.export_jpg_btn.setEnabled(True)
        self.export_pdf_btn.setEnabled(True)
        self.print_btn.setEnabled(True)
        
    def create_layout(self, rows, cols):
        # Calculate individual cell size based on the first image's aspect ratio
        if not self.images:
            return None
            
        # Use standard A4 aspect ratio (210x297mm ~ 1:1.414)
        target_width = 1000  # Arbitrary width that works for display
        target_height = int(target_width * 1.414)
        
        cell_width = target_width // cols
        cell_height = target_height // rows
        
        # Create blank white canvas
        layout_img = np.ones((target_height, target_width, 3), dtype=np.uint8) * 255
        
        for i in range(rows):
            for j in range(cols):
                idx = i * cols + j
                if idx >= len(self.images):
                    break
                    
                img = self.images[idx]
                if img is None:
                    continue
                    
                # Resize image to fit cell while maintaining aspect ratio
                h, w = img.shape[:2]
                aspect = w / h
                
                if aspect > (cell_width / cell_height):
                    # Fit to width
                    new_w = cell_width
                    new_h = int(new_w / aspect)
                else:
                    # Fit to height
                    new_h = cell_height
                    new_w = int(new_h * aspect)
                    
                resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)
                
                # Convert to RGB if needed
                if len(resized.shape) == 2:
                    resized = cv2.cvtColor(resized, cv2.COLOR_GRAY2RGB)
                elif resized.shape[2] == 1:
                    resized = cv2.cvtColor(resized, cv2.COLOR_GRAY2RGB)
                elif resized.shape[2] == 4:
                    resized = cv2.cvtColor(resized, cv2.COLOR_BGRA2RGB)
                else:
                    resized = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
                
                # Calculate position (centered in cell)
                y_offset = i * cell_height + (cell_height - new_h) // 2
                x_offset = j * cell_width + (cell_width - new_w) // 2
                
                # Place image on canvas
                layout_img[y_offset:y_offset+new_h, x_offset:x_offset+new_w] = resized
        
        return layout_img
        
    def export_as_jpg(self):
        if self.combined_image is None:
            QMessageBox.warning(self, "Error", "No layout image to export")
            return
            
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save as JPG", "", "JPEG Files (*.jpg *.jpeg)")
            
        if file_path:
            if not file_path.lower().endswith(('.jpg', '.jpeg')):
                file_path += '.jpg'
                
            cv2.imwrite(file_path, cv2.cvtColor(self.combined_image, cv2.COLOR_RGB2BGR))
            self.output_path = file_path
            QMessageBox.information(self, "Success", f"Image saved as {file_path}")
            
    def export_as_pdf(self):
        if self.combined_image is None:
            QMessageBox.warning(self, "Error", "No layout image to export")
            return
            
        # For PDF export, we'll use matplotlib
        try:
            import matplotlib.pyplot as plt
            from matplotlib.backends.backend_pdf import PdfPages
            
            file_path, _ = QFileDialog.getSaveFileName(
                self, "Save as PDF", "", "PDF Files (*.pdf)")
                
            if file_path:
                if not file_path.lower().endswith('.pdf'):
                    file_path += '.pdf'
                    
                # Convert OpenCV image to RGB for matplotlib
                img_rgb = cv2.cvtColor(self.combined_image, cv2.COLOR_BGR2RGB)
                
                # Create PDF
                with PdfPages(file_path) as pdf:
                    plt.figure(figsize=(8.27, 11.69))  # A4 size in inches
                    plt.imshow(img_rgb)
                    plt.axis('off')
                    plt.tight_layout()
                    pdf.savefig()
                    plt.close()
                    
                self.output_path = file_path
                QMessageBox.information(self, "Success", f"PDF saved as {file_path}")
                
        except ImportError:
            QMessageBox.critical(
                self, "Error", 
                "PDF export requires matplotlib. Please install it with: pip install matplotlib"
            )
            
    def print_layout(self):
        if self.combined_image is None:
            QMessageBox.warning(self, "Error", "No layout image to print")
            return
            
        # First save as temp file if no output path exists
        if not self.output_path:
            temp_file = os.path.join(os.getcwd(), "temp_print.jpg")
            cv2.imwrite(temp_file, cv2.cvtColor(self.combined_image, cv2.COLOR_RGB2BGR))
            self.output_path = temp_file
            
        try:
            os.startfile(self.output_path, "print")
        except Exception as e:
            QMessageBox.critical(self, "Print Error", f"Failed to print: {str(e)}")
            
    def resizeEvent(self, event):
        # Update preview when window is resized
        self.update_preview()
        super().resizeEvent(event)

class ImageProcessor:
    def __init__(self):
        self.images = []  # List of all loaded images
        self.current_index = -1  # Index of the currently displayed image
        self.history = []  # History for undo/redo (per image)
        self.history_index = -1
        
    @property
    def current(self):
        """Get the currently active image."""
        if 0 <= self.current_index < len(self.images):
            return self.images[self.current_index]
        return None
        
    @current.setter
    def current(self, value):
        """Set the currently active image."""
        if 0 <= self.current_index < len(self.images):
            self.images[self.current_index] = value
        else:
            raise IndexError("Current index out of range")
            
    def load(self, filepath):
        """Load an image and add it to the list."""
        img = cv2.imread(filepath)
        if img is None:
            raise ValueError("Failed to load image")
        self.images.append(img)
        self.current_index = len(self.images) - 1
        self._add_to_history()  # Add initial state to history
        
    def remove_image(self, index):
        """Remove an image from the list."""
        if 0 <= index < len(self.images):
            self.images.pop(index)
            if self.current_index >= len(self.images):
                self.current_index = len(self.images) - 1
            return True
        return False
        
    def set_current_index(self, index):
        """Switch to a different image."""
        if 0 <= index < len(self.images):
            self.current_index = index
            self._add_to_history()
            return True
        return False
        
    def _add_to_history(self, max_history=20):
        """Add current image to history with max limit"""
        if self.current is not None:
            # Truncate history if we're not at the end
            if self.history_index < len(self.history) - 1:
                self.history = self.history[:self.history_index + 1]
            self.history.append(self.current.copy())
            self.history_index = len(self.history) - 1
            
            # Limit history size
            if len(self.history) > max_history:
                self.history.pop(0)
                self.history_index -= 1

    def undo(self):
        """Revert to previous state"""
        if self.history_index > 0:
            self.history_index -= 1
            self.current = self.history[self.history_index].copy()
            return True
        return False

    def redo(self):
        """Redo to next state"""
        if self.history_index < len(self.history) - 1:
            self.history_index += 1
            self.current = self.history[self.history_index].copy()
            return True
        return False

    def save(self, filepath):
        if self.current is not None:
            success = cv2.imwrite(filepath, self.current)
            if not success:
                raise ValueError("Failed to save image")

    def reset(self):
        if hasattr(self, 'original') and self.original is not None:
            self.current = self.original.copy()
            self._add_to_history()

    def rotate(self, clockwise=True):
        if self.current is not None:
            angle = -90 if clockwise else 90
            self.current = cv2.rotate(self.current, cv2.ROTATE_90_CLOCKWISE if clockwise else cv2.ROTATE_90_COUNTERCLOCKWISE)
            self._add_to_history()

    def flip(self, horizontal=True):
        if self.current is not None:
            self.current = cv2.flip(self.current, 1 if horizontal else 0)
            self._add_to_history()

    def resize(self, width, height):
        if self.current is not None and width > 0 and height > 0:
            self.current = cv2.resize(self.current, (int(width), int(height)))
            self._add_to_history()

    def to_grayscale(self):
        if self.current is not None:
            gray = cv2.cvtColor(self.current, cv2.COLOR_BGR2GRAY)
            self.current = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
            self._add_to_history()

    def to_sepia(self):
        if self.current is not None:
            kernel = np.array([[0.272, 0.534, 0.131],
                             [0.349, 0.686, 0.168],
                             [0.393, 0.769, 0.189]])
            self.current = cv2.transform(self.current, kernel)
            self.current = np.clip(self.current, 0, 255).astype(np.uint8)
            self._add_to_history()

    def to_negative(self):
        if self.current is not None:
            self.current = cv2.bitwise_not(self.current)
            self._add_to_history()

    def blur(self):
        if self.current is not None:
            self.current = cv2.GaussianBlur(self.current, (9, 9), 0)
            self._add_to_history()

    def edge_detection(self):
        if self.current is not None:
            gray = cv2.cvtColor(self.current, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 100, 200)
            self.current = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
            self._add_to_history()

    def upscale(self, scale_factor=2):
        if self.current is not None and scale_factor > 0:
            height, width = self.current.shape[:2]
            new_width, new_height = int(width * scale_factor), int(height * scale_factor)
            self.current = cv2.resize(self.current, (new_width, new_height), interpolation=cv2.INTER_CUBIC)
            self._add_to_history()

    def reduce_size(self):
        if self.current is not None:
            percent, ok = QInputDialog.getInt(None, "Reduce Image Size", "Enter compression quality (1-100):", 50, 1, 100)
            if ok and percent > 0:
                encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), percent]
                _, encimg = cv2.imencode('.jpg', self.current, encode_param)
                self.current = cv2.imdecode(encimg, 1)
                self._add_to_history()

    def enhance_quality(self):
        if self.current is not None:
            lab = cv2.cvtColor(self.current, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            cl = clahe.apply(l)
            limg = cv2.merge((cl, a, b))
            self.current = cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)
            self._add_to_history()

    def remove_background(self):
        """Remove background from documents using thresholding"""
        if self.current is None:
            return False
            
        try:
            gray = cv2.cvtColor(self.current, cv2.COLOR_BGR2GRAY)
            thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                         cv2.THRESH_BINARY, 11, 2)
            self.current = cv2.cvtColor(thresh, cv2.COLOR_GRAY2BGR)
            self._add_to_history()
            return True
        except Exception as e:
            print(f"Error in background removal: {str(e)}")
            return False

    def apply_pen_tool_crop(self, points):
        """Apply polygon crop using pen tool points"""
        if self.current is None or len(points) < 3:
            return False

        try:
            # Create a blank mask
            height, width = self.current.shape[:2]
            mask = np.zeros((height, width), dtype=np.uint8)
            
            # Convert QPoint objects to a numpy array of points
            points_array = []
            for p in points:
                x = max(0, min(p.x(), width - 1))
                y = max(0, min(p.y(), height - 1))
                points_array.append([x, y])
            
            points_array = np.array(points_array, dtype=np.int32)
            
            # Draw filled polygon on the mask
            cv2.fillPoly(mask, [points_array], 255)
            
            # Apply the mask to the original image
            masked_image = cv2.bitwise_and(self.current, self.current, mask=mask)
            
            # Find bounding rectangle of the polygon
            x, y, w, h = cv2.boundingRect(points_array)
            
            # Ensure x, y, w, h are within image bounds
            x = max(0, x)
            y = max(0, y)
            w = min(w, width - x)
            h = min(h, height - y)
            
            # Crop the image to the bounding rectangle
            if w > 0 and h > 0:
                cropped = masked_image[y:y+h, x:x+w]
                
                # Create a white background
                white_bg = np.ones_like(cropped) * 255
                
                # Create mask for the cropped region
                cropped_mask = mask[y:y+h, x:x+w]
                
                # Place the cropped image on white background
                result = np.where(
                    np.repeat(cropped_mask[:, :, np.newaxis], 3, axis=2) > 0,
                    cropped,
                    white_bg
                )
                
                # Update the current image
                self.current = result
                self._add_to_history()
                return True
            return False
        except Exception as e:
            print(f"Error in pen tool crop: {str(e)}")
            return False


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Smart Photo Editor")
        self.processor = ImageProcessor()
        self.imageLabel = QLabel()
        self.imageLabel.setAlignment(Qt.AlignCenter)
        self.imageLabel.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        
        # Set up the scroll area
        self.scrollArea = QScrollArea()
        self.scrollArea.setWidgetResizable(True)
        self.scrollArea.setWidget(self.imageLabel)
        
        # Thumbnail bar setup
        self.thumbnail_bar = QScrollArea()
        self.thumbnail_bar.setFixedHeight(100)
        self.thumbnail_bar.setWidgetResizable(True)
        
        self.thumbnail_container = QWidget()
        self.thumbnail_layout = QHBoxLayout(self.thumbnail_container)
        self.thumbnail_layout.setSpacing(5)
        self.thumbnail_bar.setWidget(self.thumbnail_container)

        # Create a central widget to hold the scroll area
        central_widget = QWidget()
        layout = QVBoxLayout(central_widget)
        layout.addWidget(self.scrollArea)
        layout.addWidget(self.thumbnail_bar)
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.setCentralWidget(central_widget)
        self._zoom = 1.0
        self._drawing = False
        self._lastPoint = QPoint()
        self._penColor = Qt.red
        self._brushSize = 4
        self._cropMode = False
        self._cropStart = None
        self._cropEnd = None
        self._rubberBand = None
        
        # Pen tool variables
        self.pen_tool_active = False
        self.pen_points = []
        self.is_path_closed = False
        
        self.initUI()

    def initUI(self):
        menubar = self.menuBar()

        # File menu
        fileMenu = menubar.addMenu("File")
        openAct = QAction("Open", self, triggered=self.openImage)
        openAct.setShortcut("Ctrl+O")
        saveAct = QAction("Save", self, triggered=self.saveImage)
        saveAct.setShortcut("Ctrl+S")
        fileMenu.addAction(openAct)
        fileMenu.addAction(saveAct)
        closeImageAct = QAction("Close Image", self, triggered=self.closeCurrentImage)
        fileMenu.addAction(closeImageAct)

        # Edit menu
        editMenu = menubar.addMenu("Edit")
        resizeAct = QAction("Resize", self, triggered=self.resizeImage)
        drawAct = QAction("Draw", self, triggered=self.enableDrawMode)
        eraseAct = QAction("Erase", self, triggered=self.enableEraseMode)
        cropAct = QAction("Crop", self, triggered=self.enableCropMode)
        cropAct.setShortcut("Ctrl+C")
        penToolAct = QAction("Pen Tool Crop", self, triggered=self.enablePenTool)
        penToolAct.setShortcut("Ctrl+P")
        bgRemoveAct = QAction("Remove Background", self, triggered=self.removeBackground)
        
        # Undo/Redo actions
        undoAct = QAction("Undo", self, triggered=self.undo)
        undoAct.setShortcut("Ctrl+Z")
        redoAct = QAction("Redo", self, triggered=self.redo)
        redoAct.setShortcut("Ctrl+Y")
        
        editMenu.addActions([resizeAct, drawAct, eraseAct, cropAct, penToolAct, bgRemoveAct, undoAct, redoAct])

        # Transform menu
        transformMenu = menubar.addMenu("Transform")
        rotateLAct = QAction("Rotate Left", self, triggered=lambda: self.applyTransform('rotateL'))
        rotateLAct.setShortcut("Ctrl+L")
        rotateRAct = QAction("Rotate Right", self, triggered=lambda: self.applyTransform('rotateR'))
        rotateRAct.setShortcut("Ctrl+R")
        flipHAct = QAction("Flip Horizontal", self, triggered=lambda: self.applyTransform('flipH'))
        flipVAct = QAction("Flip Vertical", self, triggered=lambda: self.applyTransform('flipV'))
        transformMenu.addActions([rotateLAct, rotateRAct, flipHAct, flipVAct])

        # Filter menu
        filterMenu = menubar.addMenu("Filters")
        filterMenu.addAction("Grayscale", lambda: self.applyFilter('gray'))
        filterMenu.addAction("Sepia", lambda: self.applyFilter('sepia'))
        filterMenu.addAction("Negative", lambda: self.applyFilter('negative'))
        filterMenu.addAction("Blur", lambda: self.applyFilter('blur'))
        filterMenu.addAction("Edge Detection", lambda: self.applyFilter('edge'))

        # AI Tools menu
        aiMenu = menubar.addMenu("AI Tools")
        aiMenu.addAction("Upscale", lambda: self.applyFilter('upscale'))
        aiMenu.addAction("Compress", lambda: self.applyFilter('compress'))
        aiMenu.addAction("Enhance Quality", lambda: self.applyFilter('enhance'))

        # Print menu
        
        self.print_layout_btn = QPushButton("Print Layout")
        self.print_layout_btn.clicked.connect(self.open_layout_dialog)


        # Toolbar
        toolbar = QToolBar()
        self.addToolBar(toolbar)
        toolbar.addAction(openAct)
        toolbar.addAction(saveAct)
        toolbar.addAction(undoAct)
        toolbar.addAction(redoAct)
        toolbar.addAction(rotateLAct)
        toolbar.addAction(rotateRAct)
        toolbar.addAction(flipHAct)
        toolbar.addAction(flipVAct)
        toolbar.addAction(bgRemoveAct)
        toolbar.addWidget(self.print_layout_btn)
        
        zoomInAct = QAction("Zoom In", self, triggered=self.zoomIn)
        zoomOutAct = QAction("Zoom Out", self, triggered=self.zoomOut)
        resetZoomAct = QAction("Reset Zoom", self, triggered=self.resetZoom)
        toolbar.addAction(zoomInAct)
        toolbar.addAction(zoomOutAct)
        toolbar.addAction(resetZoomAct)
        
        fitToWindowAct = QAction("Fit to Window", self, triggered=self.fitToWindow)
        fitToWindowAct.setShortcut("Ctrl+F")
        toolbar.addAction(fitToWindowAct)
        
        self.setAcceptDrops(True)
        self.imageLabel.setAcceptDrops(True)
        
        # Brush size slider
        self.brushSizeSlider = QSlider(Qt.Horizontal)
        self.brushSizeSlider.setRange(1, 50)
        self.brushSizeSlider.setValue(self._brushSize)
        self.brushSizeSlider.valueChanged.connect(self.updateBrushSize)
        toolbar.addWidget(self.brushSizeSlider)
        
        self.colorButton = QPushButton("Color")
        self.colorButton.clicked.connect(self.chooseColor)
        toolbar.addWidget(self.colorButton)
        
        toolbar.addSeparator()

        # Pen Tool Controls (initially hidden)
        self.pen_tool_controls = QWidget()
        pen_layout = QHBoxLayout(self.pen_tool_controls)
        
        self.done_button = QPushButton('Complete Selection')
        self.undo_point_button = QPushButton('Undo Last Point')
        self.reset_pen_button = QPushButton('Reset')
        
        self.done_button.clicked.connect(self.completePenSelection)
        self.undo_point_button.clicked.connect(self.undoPenLastPoint)
        self.reset_pen_button.clicked.connect(self.resetPenSelection)
        
        pen_layout.addWidget(self.done_button)
        pen_layout.addWidget(self.undo_point_button)
        pen_layout.addWidget(self.reset_pen_button)
        
        self.statusBar().addPermanentWidget(self.pen_tool_controls)
        self.pen_tool_controls.hide()
    def open_layout_dialog(self):
        if not hasattr(self, 'processor') or not self.processor.images:
            QMessageBox.warning(self, "Error", "No images available for layout")
            return
            
        dialog = LayoutDialog(self.processor.images, self)
        dialog.exec_()
    def update_thumbnails(self):
        """Update the thumbnail bar with all loaded images."""
        # Clear existing thumbnails
        for i in reversed(range(self.thumbnail_layout.count())):
            self.thumbnail_layout.itemAt(i).widget().deleteLater()
        
        # Add new thumbnails
        for i, img in enumerate(self.processor.images):
            thumbnail = QLabel()
            thumbnail.setFixedSize(80, 80)
            
            # Convert OpenCV image to QPixmap
            rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            h, w, ch = rgb.shape
            bytes_per_line = ch * w
            qimg = QImage(rgb.data, w, h, bytes_per_line, QImage.Format_RGB888)
            pixmap = QPixmap.fromImage(qimg).scaled(80, 80, Qt.KeepAspectRatio)
            
            thumbnail.setPixmap(pixmap)
            thumbnail.mousePressEvent = lambda event, idx=i: self.switch_image(idx)
            
            # Highlight current image
            if i == self.processor.current_index:
                thumbnail.setStyleSheet("border: 2px solid red;")
            else:
                thumbnail.setStyleSheet("border: 1px solid gray;")
            
            self.thumbnail_layout.addWidget(thumbnail)

    def closeCurrentImage(self):
        """Remove the currently displayed image."""
        if len(self.processor.images) <= 1:
            QMessageBox.warning(self, "Warning", "Cannot close the last image.")
            return
        
        if self.processor.remove_image(self.processor.current_index):
            self.showImage()
            self.update_thumbnails()

    def switch_image(self, index):
        """Switch to a different image."""
        if self.processor.set_current_index(index):
            self.showImage()
            self.update_thumbnails()

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.toLocalFile().lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.gif')):
                    event.acceptProposedAction()
                    return
        event.ignore()

    def dropEvent(self, event):
        """Handle multiple dropped images."""
        for url in event.mimeData().urls():
            file_path = url.toLocalFile()
            if file_path.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.gif')):
                try:
                    self.processor.load(file_path)
                except Exception as e:
                    QMessageBox.critical(self, "Error", f"Failed to load {file_path}: {str(e)}")
        
        if self.processor.images:
            self.showImage()
            self.update_thumbnails()
            self.fitToWindow()
        event.acceptProposedAction()

    def zoomIn(self):
        """Zoom in by 25%"""
        if self.processor.current is not None:
            self._zoom *= 1.25
            self._updateZoom()

    def zoomOut(self):
        """Zoom out by 25%"""
        if self.processor.current is not None and self._zoom > 0.1:
            self._zoom /= 1.25
            self._updateZoom()

    def resetZoom(self):
        """Reset zoom to 100%"""
        self._zoom = 1.0
        self._updateZoom()

    def _updateZoom(self):
        """Update the displayed image with current zoom level"""
        if self.processor.current is not None:
            h, w = self.processor.current.shape[:2]
            new_w = int(w * self._zoom)
            new_h = int(h * self._zoom)
            
            resized = cv2.resize(self.processor.current, (new_w, new_h))
            
            if len(resized.shape) == 2:  # Grayscale
                bytesPerLine = new_w
                qImg = QImage(resized.data, new_w, new_h, bytesPerLine, QImage.Format_Grayscale8)
            else:  # Color
                rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
                bytesPerLine = 3 * new_w
                qImg = QImage(rgb.data, new_w, new_h, bytesPerLine, QImage.Format_RGB888)
            
            self.imageLabel.setPixmap(QPixmap.fromImage(qImg))
            self.imageLabel.setAlignment(Qt.AlignCenter)
            self.imageLabel.adjustSize()
            
            if self.pen_tool_active and self.pen_points:
                self.updateImageWithPenPoints()

    def fitToWindow(self):
        """Fit the image to the current window size"""
        if self.processor.current is not None and self.imageLabel.pixmap():
            scroll_width = self.scrollArea.viewport().width()
            scroll_height = self.scrollArea.viewport().height()
            
            pixmap = self.imageLabel.pixmap()
            img_width = pixmap.width()
            img_height = pixmap.height()
            
            scale = min(scroll_width / img_width, scroll_height / img_height)
            
            self._zoom = scale
            self._updateZoom()

    def undo(self):
        if self.processor.undo():
            self.showImage()
            if self.pen_tool_active:
                self.pen_points = []
                self.is_path_closed = False

    def redo(self):
        if self.processor.redo():
            self.showImage()

    def openImage(self):
        try:
            path, _ = QFileDialog.getOpenFileName(self, "Open Image", "", "Image Files (*.png *.jpg *.bmp)")
            if path:
                self.processor.load(path)
                self.showImage()
                self.resetAllTools()
                self.fitToWindow()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load image: {str(e)}")

    def saveImage(self):
        try:
            path, _ = QFileDialog.getSaveFileName(self, "Save Image", "", "PNG Files (*.png);;JPEG Files (*.jpg)")
            if path:
                self.processor.save(path)
                QMessageBox.information(self, "Success", "Image saved successfully")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save image: {str(e)}")

    def showImage(self):
        if self.processor.current is not None:
            if len(self.processor.current.shape) == 2:  # Grayscale
                h, w = self.processor.current.shape
                bytesPerLine = w
                qImg = QImage(self.processor.current.data, w, h, bytesPerLine, QImage.Format_Grayscale8)
            else:  # Color
                rgb = cv2.cvtColor(self.processor.current, cv2.COLOR_BGR2RGB)
                h, w, ch = rgb.shape
                bytesPerLine = ch * w
                qImg = QImage(rgb.data, w, h, bytesPerLine, QImage.Format_RGB888)
            
            self.imageLabel.setPixmap(QPixmap.fromImage(qImg))
            self.imageLabel.setAlignment(Qt.AlignCenter)
            self.imageLabel.adjustSize()

    def applyTransform(self, op):
        if op == 'rotateL':
            self.processor.rotate(clockwise=False)
        elif op == 'rotateR':
            self.processor.rotate(clockwise=True)
        elif op == 'flipH':
            self.processor.flip(horizontal=True)
        elif op == 'flipV':
            self.processor.flip(horizontal=False)
        self.showImage()
        if self.pen_tool_active:
            self.pen_points = []
            self.is_path_closed = False
            self.updateImageWithPenPoints()

    def applyFilter(self, ftype):
        if ftype == 'gray':
            self.processor.to_grayscale()
        elif ftype == 'sepia':
            self.processor.to_sepia()
        elif ftype == 'negative':
            self.processor.to_negative()
        elif ftype == 'blur':
            self.processor.blur()
        elif ftype == 'edge':
            self.processor.edge_detection()
        elif ftype == 'upscale':
            self.processor.upscale()
        elif ftype == 'compress':
            self.processor.reduce_size()
        elif ftype == 'enhance':
            self.processor.enhance_quality()
        self.showImage()

    def resizeImage(self):
        if self.processor.current is not None:
            w, ok1 = QInputDialog.getInt(self, "Width", "Enter new width:", min=1)
            h, ok2 = QInputDialog.getInt(self, "Height", "Enter new height:", min=1)
            if ok1 and ok2:
                self.processor.resize(w, h)
                self.showImage()

    def enableDrawMode(self):
        self.resetAllTools()
        self._drawing = True
        self._penColor = Qt.red
        self.imageLabel.setCursor(Qt.CrossCursor)
        self.statusBar().showMessage("Draw Mode: Click and drag to draw")

    def enableEraseMode(self):
        self.resetAllTools()
        self._drawing = True
        self._penColor = Qt.white
        self.imageLabel.setCursor(Qt.CrossCursor)
        self.statusBar().showMessage("Erase Mode: Click and drag to erase")
    
    def updateBrushSize(self, size):
        self._brushSize = size
        if self._drawing:
            self.imageLabel.setCursor(self.createBrushCursor(self._penColor, size))

    def createBrushCursor(self, color, size):
        pixmap = QPixmap(size * 2, size * 2)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setPen(QPen(color, 1))
        painter.setBrush(QBrush(color))
        painter.drawEllipse(0, 0, size, size)
        painter.end()
        return QCursor(pixmap)

    def chooseColor(self):
        color = QColorDialog.getColor()
        if color.isValid():
            self._penColor = color
            if self._drawing:
                self.imageLabel.setCursor(self.createBrushCursor(color, self._brushSize))

    def resetAllTools(self):
        self._drawing = False
        self._cropMode = False
        self.pen_tool_active = False
        self.pen_points = []
        self.is_path_closed = False
        self.pen_tool_controls.hide()
        self.imageLabel.setCursor(Qt.ArrowCursor)
        self.statusBar().clearMessage()
        
        if hasattr(self, '_rubberBand') and self._rubberBand:
            self._rubberBand.hide()
            self._rubberBand = None

    

    def enableCropMode(self):
        self.resetAllTools()
        self._cropMode = True
        self._cropStart = None
        self._cropEnd = None
        self.imageLabel.setCursor(Qt.CrossCursor)
        self.statusBar().showMessage("Crop Mode: Click and drag to select area")
        if hasattr(self, '_rubberBand') and self._rubberBand:
            self._rubberBand.hide()
        self._rubberBand = QRubberBand(QRubberBand.Rectangle, self.scrollArea)

    def enablePenTool(self):
        if self.processor.current is None:
            QMessageBox.warning(self, "Warning", "Please load an image first")
            return
            
        self.resetAllTools()
        self.pen_tool_active = True
        self.pen_points = []
        self.is_path_closed = False
        self.imageLabel.setCursor(Qt.CrossCursor)
        self.pen_tool_controls.show()
        self.statusBar().showMessage("Pen Tool: Click to add points, click near first point to close")

    def removeBackground(self):
        if self.processor.current is None:
            QMessageBox.warning(self, "Warning", "Please load an image first")
            return
            
        success = self.processor.remove_background()
        if success:
            self.showImage()
        else:
            QMessageBox.warning(self, "Error", "Failed to remove background")

    def getImageCoordinates(self, pos):
        """Get the image coordinates from screen coordinates"""
        if not self.imageLabel.pixmap():
            return None
            
        viewport = self.scrollArea.viewport()
        viewport_pos = viewport.mapFrom(self, pos)
        
        scroll_x = self.scrollArea.horizontalScrollBar().value()
        scroll_y = self.scrollArea.verticalScrollBar().value()
        
        label_pos = self.imageLabel.mapFrom(viewport, viewport_pos)
        
        pixmap = self.imageLabel.pixmap()
        if not pixmap:
            return None
            
        pix_width = pixmap.width()
        pix_height = pixmap.height()
        
        label_width = self.imageLabel.width()
        label_height = self.imageLabel.height()
        x_offset = max(0, (label_width - pix_width) // 2)
        y_offset = max(0, (label_height - pix_height) // 2)
        
        adjusted_x = label_pos.x() - x_offset + scroll_x
        adjusted_y = label_pos.y() - y_offset + scroll_y
        
        adjusted_x = max(0, min(adjusted_x, pix_width - 1))
        adjusted_y = max(0, min(adjusted_y, pix_height - 1))
        
        if pix_width > 0 and pix_height > 0 and self.processor.current is not None:
            img_x = int(adjusted_x * (self.processor.current.shape[1] / pix_width))
            img_y = int(adjusted_y * (self.processor.current.shape[0] / pix_height))
            return QPoint(img_x, img_y)
        
        return None

    def penToolMousePressEvent(self, event):
        if not self.pen_tool_active or self.processor.current is None:
            return
            
        adjusted_pos = self.getImageCoordinates(event.pos())
        if adjusted_pos is None:
            return
        
        if len(self.pen_points) > 2:
            first_point = self.pen_points[0]
            distance = ((adjusted_pos.x() - first_point.x())**2 + 
                       (adjusted_pos.y() - first_point.y())**2)**0.5
            
            if distance < 10:
                self.completePenSelection()
                return
        
        self.pen_points.append(adjusted_pos)
        self.undo_point_button.setEnabled(True)
        self.updateImageWithPenPoints()

    def updateImageWithPenPoints(self):
        if self.processor.current is None or not self.pen_points:
            return
            
        current_pixmap = self.imageLabel.pixmap()
        if current_pixmap is None:
            return
            
        pixmap_copy = QPixmap(current_pixmap)
        painter = QPainter(pixmap_copy)
        
        line_pen = QPen(QColor(255, 0, 0))
        line_pen.setWidth(2)
        painter.setPen(line_pen)
        
        scale_x = pixmap_copy.width() / self.processor.current.shape[1]
        scale_y = pixmap_copy.height() / self.processor.current.shape[0]
        
        scaled_points = [QPoint(int(p.x() * scale_x), int(p.y() * scale_y)) for p in self.pen_points]
        
        for i in range(len(scaled_points) - 1):
            painter.drawLine(scaled_points[i], scaled_points[i + 1])
            
        if self.is_path_closed and len(scaled_points) > 2:
            painter.drawLine(scaled_points[-1], scaled_points[0])
            
        point_pen = QPen(QColor(0, 0, 255))
        point_pen.setWidth(6)
        painter.setPen(point_pen)
        
        for point in scaled_points:
            painter.drawEllipse(point, 5, 5)
            
        painter.end()
        self.imageLabel.setPixmap(pixmap_copy)

    def undoPenLastPoint(self):
        if len(self.pen_points) > 0:
            self.pen_points.pop()
            if len(self.pen_points) == 0:
                self.undo_point_button.setEnabled(False)
            self.showImage()
            self.updateImageWithPenPoints()

    def resetPenSelection(self):
        self.pen_points = []
        self.is_path_closed = False
        self.undo_point_button.setEnabled(False)
        self.showImage()

    def completePenSelection(self):
        if len(self.pen_points) < 3:
            QMessageBox.warning(self, "Warning", "Please add at least 3 points to create a valid selection.")
            return
            
        self.is_path_closed = True
        self.updateImageWithPenPoints()
        
        success = self.processor.apply_pen_tool_crop(self.pen_points)
        if success:
            self.showImage()
            self.pen_points = []
            self.is_path_closed = False
            self.pen_tool_active = False
            self.pen_tool_controls.hide()
            self.imageLabel.setCursor(Qt.ArrowCursor)
            self.statusBar().clearMessage()
        else:
            QMessageBox.warning(self, "Warning", "Failed to crop the image. Please try again.")

    def mousePressEvent(self, event):
        if self.pen_tool_active:
            self.penToolMousePressEvent(event)
        elif self._cropMode and event.button() == Qt.LeftButton:
            viewport_pos = event.pos()
            scroll_pos = self.scrollArea.viewport().mapFrom(self, viewport_pos)
            
            scroll_x = self.scrollArea.horizontalScrollBar().value()
            scroll_y = self.scrollArea.verticalScrollBar().value()
            adjusted_pos = QPoint(scroll_pos.x() + scroll_x, scroll_pos.y() + scroll_y)
            
            self._cropStart = adjusted_pos
            self._cropEnd = adjusted_pos
            
            self._rubberBand.setGeometry(QRect(adjusted_pos, QSize()))
            self._rubberBand.show()
            
        elif event.button() == Qt.LeftButton and self._drawing:
            adjusted_pos = self.getImageCoordinates(event.pos())
            if adjusted_pos is not None:
                self._lastPoint = adjusted_pos

    def mouseMoveEvent(self, event):
        if self.pen_tool_active:
            pass
        elif self._cropMode and self._cropStart and hasattr(self, '_rubberBand') and self._rubberBand:
            viewport_pos = event.pos()
            scroll_pos = self.scrollArea.viewport().mapFrom(self, viewport_pos)
            
            scroll_x = self.scrollArea.horizontalScrollBar().value()
            scroll_y = self.scrollArea.verticalScrollBar().value()
            adjusted_pos = QPoint(scroll_pos.x() + scroll_x, scroll_pos.y() + scroll_y)
            
            self._cropEnd = adjusted_pos
            
            self._rubberBand.setGeometry(QRect(self._cropStart, adjusted_pos).normalized())
            
        elif (event.buttons() & Qt.LeftButton) and self._drawing:
            adjusted_pos = self.getImageCoordinates(event.pos())
            if adjusted_pos is None:
                return
                
            pixmap = self.imageLabel.pixmap()
            if pixmap:
                temp_pixmap = QPixmap(pixmap)
                painter = QPainter(temp_pixmap)
                pen = QPen(self._penColor, self._brushSize, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
                painter.setPen(pen)

                scale_x = pixmap.width() / self.processor.current.shape[1]
                scale_y = pixmap.height() / self.processor.current.shape[0]
                
                start_point = QPoint(int(self._lastPoint.x() * scale_x), int(self._lastPoint.y() * scale_y))
                end_point = QPoint(int(adjusted_pos.x() * scale_x), int(adjusted_pos.y() * scale_y))
                
                painter.drawLine(start_point, end_point)
                painter.end()
                self.imageLabel.setPixmap(temp_pixmap)
                self._lastPoint = adjusted_pos

    def mouseReleaseEvent(self, event):
        if self.pen_tool_active:
            pass
        elif self._cropMode and event.button() == Qt.LeftButton and self._cropStart:
            viewport_pos = event.pos()
            scroll_pos = self.scrollArea.viewport().mapFrom(self, viewport_pos)
            
            scroll_x = self.scrollArea.horizontalScrollBar().value()
            scroll_y = self.scrollArea.verticalScrollBar().value()
            adjusted_pos = QPoint(scroll_pos.x() + scroll_x, scroll_pos.y() + scroll_y)
            
            self._cropEnd = adjusted_pos
            
            if hasattr(self, '_rubberBand') and self._rubberBand:
                self._rubberBand.hide()
                
            self.performCrop()
            self._cropMode = False
            self.imageLabel.setCursor(Qt.ArrowCursor)
            self.statusBar().clearMessage()
            
        elif event.button() == Qt.LeftButton and self._drawing:
            self._drawing = False
            if self.processor.current is not None:
                try:
                    temp_file = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
                    self.imageLabel.pixmap().save(temp_file.name)
                    self.processor.current = cv2.imread(temp_file.name)
                    temp_file.close()
                    os.unlink(temp_file.name)
                    self.processor._add_to_history()
                except Exception as e:
                    QMessageBox.warning(self, "Error", f"Failed to save drawing: {str(e)}")

    def performCrop(self):
        if not (self._cropStart and self._cropEnd):
            return
            
        pixmap = self.imageLabel.pixmap()
        if not pixmap:
            return
        
        scroll_x = self.scrollArea.horizontalScrollBar().value()
        scroll_y = self.scrollArea.verticalScrollBar().value()
        
        label_width = self.imageLabel.width()
        label_height = self.imageLabel.height()
        pix_width = pixmap.width()
        pix_height = pixmap.height()
        x_offset = max(0, (label_width - pix_width) // 2)
        y_offset = max(0, (label_height - pix_height) // 2)
        
        adjusted_x1 = max(0, self._cropStart.x() - x_offset - scroll_x)
        adjusted_y1 = max(0, self._cropStart.y() - y_offset - scroll_y)
        adjusted_x2 = max(0, self._cropEnd.x() - x_offset - scroll_x)
        adjusted_y2 = max(0, self._cropEnd.y() - y_offset - scroll_y)
        
        x1 = min(adjusted_x1, adjusted_x2)
        y1 = min(adjusted_y1, adjusted_y2)
        x2 = max(adjusted_x1, adjusted_x2)
        y2 = max(adjusted_y1, adjusted_y2)
        
        x1 = max(0, min(x1, pix_width - 1))
        y1 = max(0, min(y1, pix_height - 1))
        x2 = max(0, min(x2, pix_width - 1))
        y2 = max(0, min(y2, pix_height - 1))
        
        if x2 <= x1 or y2 <= y1:
            QMessageBox.warning(self, "Warning", "Invalid crop selection")
            return

        cropped_qimg = pixmap.copy(QRect(QPoint(x1, y1), QPoint(x2, y2)))
        self.imageLabel.setPixmap(cropped_qimg)
        self.imageLabel.adjustSize()
        
        try:
            temp_file = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
            cropped_qimg.save(temp_file.name)
            self.processor.current = cv2.imread(temp_file.name)
            temp_file.close()
            os.unlink(temp_file.name)
            self.processor._add_to_history()
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to save cropped image: {str(e)}")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec_())