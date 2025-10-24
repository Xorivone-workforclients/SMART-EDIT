import sys
import numpy as np
import cv2
import tempfile
import os
from PyQt5.QtWidgets import (QMainWindow, QApplication, QLabel, QFileDialog, QAction,
                             QToolBar, QVBoxLayout, QWidget, QScrollArea, QMessageBox,
                             QInputDialog, QMenu, QRubberBand, QPushButton, QHBoxLayout,
                             QDockWidget, QStyleFactory, QColorDialog, QSizePolicy,QListWidget)
from PyQt5.QtPrintSupport import QPrintDialog, QPrinter
from PyQt5.QtGui import QPalette
from PyQt5.QtGui import QPixmap, QImage, QPainter, QPen, QColor, QIcon, QFont
from PyQt5.QtCore import Qt, QPoint, QRect, QSize, QEvent, QSize


class ImageProcessor:
    def __init__(self):
        self.original = None
        self.current = None
        self.history = []  # Stores all previous states
        self.history_index = -1  # Current position in history

    def load(self, filepath):
        self.original = cv2.imread(filepath)
        self.current = self.original.copy()
        self._add_to_history()  # Add initial state to history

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
            cv2.imwrite(filepath, self.current)

    def reset(self):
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
        if self.current is not None:
            self.current = cv2.resize(self.current, (width, height))
            self._add_to_history()

    def to_grayscale(self):
        if self.current is not None:
            self.current = cv2.cvtColor(self.current, cv2.COLOR_BGR2GRAY)
            self.current = cv2.cvtColor(self.current, cv2.COLOR_GRAY2BGR)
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
        if self.current is not None:
            height, width = self.current.shape[:2]
            new_width, new_height = int(width * scale_factor), int(height * scale_factor)
            self.current = cv2.resize(self.current, (new_width, new_height), interpolation=cv2.INTER_CUBIC)
            self._add_to_history()

    def reduce_size(self):
        if self.current is not None:
            percent, ok = QInputDialog.getInt(None, "Reduce Image Size", "Enter compression quality (1-100):", 50, 1, 100)
            if ok:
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

    def apply_pen_tool_crop(self, points):
        """Apply polygon crop using pen tool points"""
        if self.current is None or len(points) < 3:
            return False

        try:
            # Create a blank mask
            mask = np.zeros(self.current.shape[:2], dtype=np.uint8)
            
            # Convert QPoint objects to a numpy array of points
            # Ensure points are within image boundaries
            height, width = self.current.shape[:2]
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
                self.current = np.where(
                    np.repeat(cropped_mask[:, :, np.newaxis], 3, axis=2) > 0,
                    cropped,
                    white_bg
                )
                
                self._add_to_history()
                return True
            else:
                return False
        except Exception as e:
            print(f"Error in pen tool crop: {str(e)}")
            return False
    # ... (keep your existing ImageProcessor class exactly the same) ...

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Smart Photo Editor")
        self.processor = ImageProcessor()
        
        # Set application style to Fusion for modern look
        QApplication.setStyle(QStyleFactory.create('Fusion'))
        
        # Set dark palette
        self.setDarkPalette()
        
        # Set window icon
        self.setWindowIcon(QIcon("buikl.jpeg"))
        
        # Main widgets
        self.imageLabel = QLabel()
        self.imageLabel.setAlignment(Qt.AlignCenter)
        self.imageLabel.setBackgroundRole(QPalette.Dark)
        self.imageLabel.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        
        self.scrollArea = QScrollArea()
        self.scrollArea.setWidget(self.imageLabel)
        self.scrollArea.setWidgetResizable(True)
        self.setCentralWidget(self.scrollArea)
        
        # State variables
        self._zoom = 1.0
        self._drawing = False
        self._lastPoint = QPoint()
        self._penColor = Qt.red
        self._cropMode = False
        self._cropStart = None
        self._cropEnd = None
        self._rubberBand = None
        
        # Pen tool variables
        self.pen_tool_active = False
        self.pen_points = []
        self.is_path_closed = False
        
        self.initUI()
        
        # Set initial window size
        self.resize(1000, 700)
        
        # Status bar with permanent widgets
        self.statusBar().setFont(QFont("Segoe UI", 9))
        self.zoomLabel = QLabel("Zoom: 100%")
        self.imageSizeLabel = QLabel("No image loaded")
        self.statusBar().addPermanentWidget(self.zoomLabel)
        self.statusBar().addPermanentWidget(self.imageSizeLabel)

    def setDarkPalette(self):
        dark_palette = QPalette()
        dark_palette.setColor(QPalette.Window, QColor(53, 53, 53))
        dark_palette.setColor(QPalette.WindowText, Qt.white)
        dark_palette.setColor(QPalette.Base, QColor(25, 25, 25))
        dark_palette.setColor(QPalette.AlternateBase, QColor(53, 53, 53))
        dark_palette.setColor(QPalette.ToolTipBase, Qt.white)
        dark_palette.setColor(QPalette.ToolTipText, Qt.white)
        dark_palette.setColor(QPalette.Text, Qt.white)
        dark_palette.setColor(QPalette.Button, QColor(53, 53, 53))
        dark_palette.setColor(QPalette.ButtonText, Qt.white)
        dark_palette.setColor(QPalette.BrightText, Qt.red)
        dark_palette.setColor(QPalette.Link, QColor(42, 130, 218))
        dark_palette.setColor(QPalette.Highlight, QColor(42, 130, 218))
        dark_palette.setColor(QPalette.HighlightedText, Qt.black)
        QApplication.setPalette(dark_palette)
        
        # Set style sheet for additional styling
        self.setStyleSheet("""
            QMenu::item:selected { background-color: rgb(42, 130, 218); }
            QToolBar { border: none; }
            QDockWidget { titlebar-close-icon: url(close.png); titlebar-normal-icon: url(float.png); }
            QDockWidget::title { text-align: left; padding-left: 5px; background: rgb(53, 53, 53); }
            QPushButton:hover { background-color: rgb(70, 70, 70); }
            QPushButton:pressed { background-color: rgb(42, 130, 218); }
        """)

    def initUI(self):
        # Create actions with icons and tooltips
        self.createActions()
        
        # Setup menus
        self.createMenus()
        
        # Setup toolbars
        self.createToolBars()
        
        # Setup dock widgets for tools
        self.createDockWidgets()
        
        # Setup status bar
        self.statusBar().showMessage("Ready")
    def openImage(self):
        """Open an image file"""
        filepath, _ = QFileDialog.getOpenFileName(self, "Open Image", "", 
                                                "Image Files (*.png *.jpg *.jpeg *.bmp *.gif)")
        if filepath:
            self.processor.load(filepath)
            self.showImage()
            self._zoom = 1.0
            self.statusBar().showMessage(f"Opened: {filepath}", 3000)

    def saveImage(self):
        """Save the current image"""
        if self.processor.current is not None:
            filepath, _ = QFileDialog.getSaveFileName(self, "Save Image", "", 
                                                    "PNG (*.png);;JPEG (*.jpg *.jpeg);;BMP (*.bmp)")
            if filepath:
                self.processor.save(filepath)
                self.statusBar().showMessage(f"Saved: {filepath}", 3000)

    def printImage(self):
        """Print the current image"""
        if self.processor.current is not None:
            printer = QPrinter()
            dialog = QPrintDialog(printer, self)
            if dialog.exec_() == QPrintDialog.Accepted:
                painter = QPainter()
                painter.begin(printer)
                
                # Scale the pixmap to fit the page while maintaining aspect ratio
                pixmap = self.imageLabel.pixmap()
                if pixmap:
                    page_rect = printer.pageRect()
                    pixmap_rect = pixmap.rect()
                    
                    # Calculate scale factor
                    scale = min(page_rect.width() / pixmap_rect.width(),
                            page_rect.height() / pixmap_rect.height())
                    
                    # Calculate position to center the image
                    x = (page_rect.width() - pixmap_rect.width() * scale) / 2
                    y = (page_rect.height() - pixmap_rect.height() * scale) / 2
                    
                    painter.drawPixmap(QRect(x, y, 
                                            pixmap_rect.width() * scale, 
                                            pixmap_rect.height() * scale), 
                                    pixmap, pixmap_rect)
                
                painter.end()

    def undo(self):
        """Undo the last operation"""
        if self.processor.undo():
            self.showImage()
            self.statusBar().showMessage("Undo successful", 2000)

    def redo(self):
        """Redo the last undone operation"""
        if self.processor.redo():
            self.showImage()
            self.statusBar().showMessage("Redo successful", 2000)

    def resizeImage(self):
        """Resize the image"""
        if self.processor.current is not None:
            width, ok1 = QInputDialog.getInt(self, "Resize Image", "Enter width:", 
                                        self.processor.current.shape[1], 10, 10000)
            if ok1:
                height, ok2 = QInputDialog.getInt(self, "Resize Image", "Enter height:", 
                                                self.processor.current.shape[0], 10, 10000)
                if ok2:
                    self.processor.resize(width, height)
                    self.showImage()
                    self.statusBar().showMessage(f"Resized to {width}x{height}", 3000)

    def enableDrawMode(self):
        """Enable drawing mode"""
        self._drawing = True
        self._cropMode = False
        self.pen_tool_active = False
        self.statusBar().showMessage("Drawing mode enabled - click and drag to draw", 3000)

    def enableEraseMode(self):
        """Enable erase mode"""
        self._drawing = True
        self._cropMode = False
        self.pen_tool_active = False
        self._penColor = QColor(Qt.white)  # Erase with white color
        self.colorButton.setStyleSheet("background-color: white; border: 1px solid white;")
        self.statusBar().showMessage("Erase mode enabled - click and drag to erase", 3000)

    def enableCropMode(self):
        """Enable crop mode"""
        self._drawing = False
        self._cropMode = True
        self.pen_tool_active = False
        self.statusBar().showMessage("Crop mode enabled - click and drag to select area", 3000)

    def enablePenTool(self):
        """Enable pen tool for freeform cropping"""
        self._drawing = False
        self._cropMode = False
        self.pen_tool_active = True
        self.pen_points = []
        self.is_path_closed = False
        self.statusBar().showMessage("Pen tool enabled - click to draw points, right-click to complete", 3000)

    def applyTransform(self, transform):
        """Apply the specified transform"""
        if self.processor.current is not None:
            if transform == 'rotateL':
                self.processor.rotate(clockwise=False)
            elif transform == 'rotateR':
                self.processor.rotate(clockwise=True)
            elif transform == 'flipH':
                self.processor.flip(horizontal=True)
            elif transform == 'flipV':
                self.processor.flip(horizontal=False)
            
            self.showImage()
            self.statusBar().showMessage(f"Applied {transform} transform", 2000)

    def applyFilter(self, filter_type):
        """Apply the specified filter"""
        if self.processor.current is not None:
            if filter_type == 'gray':
                self.processor.to_grayscale()
            elif filter_type == 'sepia':
                self.processor.to_sepia()
            elif filter_type == 'negative':
                self.processor.to_negative()
            elif filter_type == 'blur':
                self.processor.blur()
            elif filter_type == 'edge':
                self.processor.edge_detection()
            elif filter_type == 'upscale':
                self.processor.upscale()
            elif filter_type == 'compress':
                self.processor.reduce_size()
            elif filter_type == 'enhance':
                self.processor.enhance_quality()
            
            self.showImage()
            self.statusBar().showMessage(f"Applied {filter_type} filter", 2000)
    def createActions(self):
        # File actions
        self.openAct = QAction(QIcon.fromTheme("document-open"), "&Open", self,
                              shortcut="Ctrl+O", triggered=self.openImage,
                              statusTip="Open an image file", toolTip="Open image (Ctrl+O)")
        
        self.saveAct = QAction(QIcon.fromTheme("document-save"), "&Save", self,
                              shortcut="Ctrl+S", triggered=self.saveImage,
                              statusTip="Save the current image", toolTip="Save image (Ctrl+S)")
        
        self.printAct = QAction(QIcon.fromTheme("document-print"), "&Print", self,
                               triggered=self.printImage,
                               statusTip="Print the current image", toolTip="Print image")
        
        self.exitAct = QAction(QIcon.fromTheme("application-exit"), "E&xit", self,
                              shortcut="Ctrl+Q", triggered=self.close,
                              statusTip="Exit the application", toolTip="Exit (Ctrl+Q)")
        
        # Edit actions
        self.undoAct = QAction(QIcon.fromTheme("edit-undo"), "&Undo", self,
                              shortcut="Ctrl+Z", triggered=self.undo,
                              statusTip="Undo the last operation", toolTip="Undo (Ctrl+Z)")
        
        self.redoAct = QAction(QIcon.fromTheme("edit-redo"), "&Redo", self,
                              shortcut="Ctrl+Y", triggered=self.redo,
                              statusTip="Redo the last undone operation", toolTip="Redo (Ctrl+Y)")
        
        self.resizeAct = QAction(QIcon.fromTheme("image-resize"), "&Resize", self,
                                triggered=self.resizeImage,
                                statusTip="Resize the image", toolTip="Resize image")
        
        self.drawAct = QAction(QIcon.fromTheme("draw-brush"), "&Draw", self,
                              triggered=self.enableDrawMode,
                              statusTip="Enable drawing mode", toolTip="Draw mode")
        
        self.eraseAct = QAction(QIcon.fromTheme("draw-eraser"), "&Erase", self,
                               triggered=self.enableEraseMode,
                               statusTip="Enable erase mode", toolTip="Erase mode")
        
        self.cropAct = QAction(QIcon.fromTheme("image-crop"), "&Crop", self,
                              triggered=self.enableCropMode,
                              statusTip="Enable crop mode", toolTip="Crop mode")
        
        self.penToolAct = QAction(QIcon.fromTheme("draw-freehand"), "&Pen Tool", self,
                                 triggered=self.enablePenTool,
                                 statusTip="Enable pen tool for freeform cropping", toolTip="Pen tool")
        
        # View actions
        self.zoomInAct = QAction(QIcon.fromTheme("zoom-in"), "Zoom &In", self,
                                shortcut="Ctrl++", triggered=self.zoomIn,
                                statusTip="Zoom in", toolTip="Zoom in (Ctrl++)")
        
        self.zoomOutAct = QAction(QIcon.fromTheme("zoom-out"), "Zoom &Out", self,
                                 shortcut="Ctrl+-", triggered=self.zoomOut,
                                 statusTip="Zoom out", toolTip="Zoom out (Ctrl+-)")
        
        self.resetZoomAct = QAction(QIcon.fromTheme("zoom-original"), "&Reset Zoom", self,
                                  shortcut="Ctrl+0", triggered=self.resetZoom,
                                  statusTip="Reset zoom to 100%", toolTip="Reset zoom (Ctrl+0)")
        
        self.fitToWindowAct = QAction(QIcon.fromTheme("zoom-fit-best"), "&Fit to Window", self,
                                    shortcut="Ctrl+F", triggered=self.fitToWindow,
                                    statusTip="Fit image to window", toolTip="Fit to window (Ctrl+F)")
        
        # Transform actions
        self.rotateLAct = QAction(QIcon.fromTheme("object-rotate-left"), "Rotate &Left", self,
                                 shortcut="Ctrl+L", triggered=lambda: self.applyTransform('rotateL'),
                                 statusTip="Rotate image 90° counter-clockwise", toolTip="Rotate left (Ctrl+L)")
        
        self.rotateRAct = QAction(QIcon.fromTheme("object-rotate-right"), "Rotate &Right", self,
                                 shortcut="Ctrl+R", triggered=lambda: self.applyTransform('rotateR'),
                                 statusTip="Rotate image 90° clockwise", toolTip="Rotate right (Ctrl+R)")
        
        self.flipHAct = QAction(QIcon.fromTheme("object-flip-horizontal"), "Flip &Horizontal", self,
                               triggered=lambda: self.applyTransform('flipH'),
                               statusTip="Flip image horizontally", toolTip="Flip horizontal")
        
        self.flipVAct = QAction(QIcon.fromTheme("object-flip-vertical"), "Flip &Vertical", self,
                               triggered=lambda: self.applyTransform('flipV'),
                               statusTip="Flip image vertically", toolTip="Flip vertical")
        
        # Filter actions
        self.grayAct = QAction("&Grayscale", self,
                              triggered=lambda: self.applyFilter('gray'),
                              statusTip="Convert image to grayscale", toolTip="Grayscale")
        
        self.sepiaAct = QAction("&Sepia", self,
                               triggered=lambda: self.applyFilter('sepia'),
                               statusTip="Apply sepia tone filter", toolTip="Sepia")
        
        self.negativeAct = QAction("&Negative", self,
                                  triggered=lambda: self.applyFilter('negative'),
                                  statusTip="Invert image colors", toolTip="Negative")
        
        self.blurAct = QAction("&Blur", self,
                              triggered=lambda: self.applyFilter('blur'),
                              statusTip="Apply Gaussian blur", toolTip="Blur")
        
        self.edgeAct = QAction("&Edge Detection", self,
                              triggered=lambda: self.applyFilter('edge'),
                              statusTip="Apply edge detection filter", toolTip="Edge detection")
        
        # AI Tools actions
        self.upscaleAct = QAction(QIcon.fromTheme("zoom-in"), "&Upscale", self,
                                 triggered=lambda: self.applyFilter('upscale'),
                                 statusTip="Upscale image using interpolation", toolTip="Upscale image")
        
        self.compressAct = QAction(QIcon.fromTheme("document-save-as"), "&Compress", self,
                                  triggered=lambda: self.applyFilter('compress'),
                                  statusTip="Reduce image file size", toolTip="Compress image")
        
        self.enhanceAct = QAction(QIcon.fromTheme("image-auto-adjust"), "&Enhance Quality", self,
                                 triggered=lambda: self.applyFilter('enhance'),
                                 statusTip="Enhance image quality using CLAHE", toolTip="Enhance quality")

    def createMenus(self):
        # File menu
        fileMenu = self.menuBar().addMenu("&File")
        fileMenu.addAction(self.openAct)
        fileMenu.addAction(self.saveAct)
        fileMenu.addSeparator()
        fileMenu.addAction(self.printAct)
        fileMenu.addSeparator()
        fileMenu.addAction(self.exitAct)
        
        # Edit menu
        editMenu = self.menuBar().addMenu("&Edit")
        editMenu.addAction(self.undoAct)
        editMenu.addAction(self.redoAct)
        editMenu.addSeparator()
        editMenu.addAction(self.resizeAct)
        editMenu.addAction(self.drawAct)
        editMenu.addAction(self.eraseAct)
        editMenu.addAction(self.cropAct)
        editMenu.addAction(self.penToolAct)
        
        # View menu
        viewMenu = self.menuBar().addMenu("&View")
        viewMenu.addAction(self.zoomInAct)
        viewMenu.addAction(self.zoomOutAct)
        viewMenu.addAction(self.resetZoomAct)
        viewMenu.addSeparator()
        viewMenu.addAction(self.fitToWindowAct)
        
        # Transform menu
        transformMenu = self.menuBar().addMenu("&Transform")
        transformMenu.addAction(self.rotateLAct)
        transformMenu.addAction(self.rotateRAct)
        transformMenu.addSeparator()
        transformMenu.addAction(self.flipHAct)
        transformMenu.addAction(self.flipVAct)
        
        # Filter menu
        filterMenu = self.menuBar().addMenu("&Filters")
        filterMenu.addAction(self.grayAct)
        filterMenu.addAction(self.sepiaAct)
        filterMenu.addAction(self.negativeAct)
        filterMenu.addSeparator()
        filterMenu.addAction(self.blurAct)
        filterMenu.addAction(self.edgeAct)
        
        # AI Tools menu
        aiMenu = self.menuBar().addMenu("&AI Tools")
        aiMenu.addAction(self.upscaleAct)
        aiMenu.addAction(self.compressAct)
        aiMenu.addAction(self.enhanceAct)

    def createToolBars(self):
        # Main toolbar
        self.mainToolBar = QToolBar("Main Toolbar")
        self.mainToolBar.setIconSize(QSize(24, 24))
        self.addToolBar(Qt.TopToolBarArea, self.mainToolBar)
        
        self.mainToolBar.addAction(self.openAct)
        self.mainToolBar.addAction(self.saveAct)
        self.mainToolBar.addSeparator()
        self.mainToolBar.addAction(self.undoAct)
        self.mainToolBar.addAction(self.redoAct)
        self.mainToolBar.addSeparator()
        self.mainToolBar.addAction(self.rotateLAct)
        self.mainToolBar.addAction(self.rotateRAct)
        self.mainToolBar.addAction(self.flipHAct)
        self.mainToolBar.addAction(self.flipVAct)
        self.mainToolBar.addSeparator()
        self.mainToolBar.addAction(self.zoomInAct)
        self.mainToolBar.addAction(self.zoomOutAct)
        self.mainToolBar.addAction(self.resetZoomAct)
        self.mainToolBar.addAction(self.fitToWindowAct)
        
        # Drawing tools toolbar
        self.drawToolBar = QToolBar("Drawing Tools")
        self.drawToolBar.setIconSize(QSize(24, 24))
        self.addToolBar(Qt.LeftToolBarArea, self.drawToolBar)
        
        self.drawToolBar.addAction(self.drawAct)
        self.drawToolBar.addAction(self.eraseAct)
        self.drawToolBar.addAction(self.cropAct)
        self.drawToolBar.addAction(self.penToolAct)
        
        # Color selection button
        self.colorButton = QPushButton()
        self.colorButton.setFixedSize(32, 32)
        self.colorButton.setStyleSheet("background-color: red; border: 1px solid white;")
        self.colorButton.clicked.connect(self.selectColor)
        self.drawToolBar.addWidget(self.colorButton)

    def createDockWidgets(self):
        # Tools dock widget
        toolsDock = QDockWidget("Tools", self)
        toolsDock.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        
        toolsWidget = QWidget()
        toolsLayout = QVBoxLayout()
        
        # Add tool buttons to the dock
        self.aiToolsBtn = QPushButton("AI Tools")
        self.aiToolsBtn.setIcon(QIcon.fromTheme("preferences-system"))
        self.aiToolsBtn.clicked.connect(self.showAITools)
        
        self.filtersBtn = QPushButton("Filters")
        self.filtersBtn.setIcon(QIcon.fromTheme("applications-graphics"))
        self.filtersBtn.clicked.connect(self.showFilters)
        
        self.transformBtn = QPushButton("Transforms")
        self.transformBtn.setIcon(QIcon.fromTheme("transform-move"))
        self.transformBtn.clicked.connect(self.showTransforms)
        
        toolsLayout.addWidget(self.aiToolsBtn)
        toolsLayout.addWidget(self.filtersBtn)
        toolsLayout.addWidget(self.transformBtn)
        toolsLayout.addStretch()
        
        toolsWidget.setLayout(toolsLayout)
        toolsDock.setWidget(toolsWidget)
        self.addDockWidget(Qt.LeftDockWidgetArea, toolsDock)
        
        # History dock widget
        historyDock = QDockWidget("History", self)
        historyDock.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        
        historyWidget = QWidget()
        historyLayout = QVBoxLayout()
        
        # Add history controls
        self.historyLabel = QLabel("Image History")
        self.historyList = QListWidget()
        self.historyList.setMaximumHeight(150)
        
        historyLayout.addWidget(self.historyLabel)
        historyLayout.addWidget(self.historyList)
        historyLayout.addStretch()
        
        historyWidget.setLayout(historyLayout)
        historyDock.setWidget(historyWidget)
        self.addDockWidget(Qt.RightDockWidgetArea, historyDock)

    def selectColor(self):
        color = QColorDialog.getColor(self._penColor, self, "Select Drawing Color")
        if color.isValid():
            self._penColor = color
            self.colorButton.setStyleSheet(f"background-color: {color.name()}; border: 1px solid white;")

    def showAITools(self):
        # Show AI tools menu at button position
        menu = QMenu(self)
        menu.addAction(self.upscaleAct)
        menu.addAction(self.compressAct)
        menu.addAction(self.enhanceAct)
        menu.exec_(self.aiToolsBtn.mapToGlobal(QPoint(0, self.aiToolsBtn.height())))

    def showFilters(self):
        # Show filters menu at button position
        menu = QMenu(self)
        menu.addAction(self.grayAct)
        menu.addAction(self.sepiaAct)
        menu.addAction(self.negativeAct)
        menu.addSeparator()
        menu.addAction(self.blurAct)
        menu.addAction(self.edgeAct)
        menu.exec_(self.filtersBtn.mapToGlobal(QPoint(0, self.filtersBtn.height())))

    def showTransforms(self):
        # Show transforms menu at button position
        menu = QMenu(self)
        menu.addAction(self.rotateLAct)
        menu.addAction(self.rotateRAct)
        menu.addSeparator()
        menu.addAction(self.flipHAct)
        menu.addAction(self.flipVAct)
        menu.exec_(self.transformBtn.mapToGlobal(QPoint(0, self.transformBtn.height())))

    # ... (keep all your existing methods exactly the same, including zoomIn, zoomOut, etc.) ...

    def showImage(self):
        if self.processor.current is not None:
            rgb = cv2.cvtColor(self.processor.current, cv2.COLOR_BGR2RGB)
            h, w, ch = rgb.shape
            bytesPerLine = ch * w
            qImg = QImage(rgb.data, w, h, bytesPerLine, QImage.Format_RGB888)
            self.imageLabel.setPixmap(QPixmap.fromImage(qImg))
            self.imageLabel.adjustSize()
            
            # Update status bar info
            self.imageSizeLabel.setText(f"Size: {w}×{h}")
            self.zoomLabel.setText(f"Zoom: {int(self._zoom * 100)}%")
            
            # Update history list
            self.updateHistoryList()

    def updateHistoryList(self):
        self.historyList.clear()
        for i, img in enumerate(self.processor.history):
            self.historyList.addItem(f"State {i+1}")
        self.historyList.setCurrentRow(self.processor.history_index)

    # ... (keep all other existing methods exactly the same) ...

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    win = MainWindow()
    win.show()
    sys.exit(app.exec_())