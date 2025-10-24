import sys
import numpy as np
import cv2
import tempfile
import os
from PyQt5.QtWidgets import (QMainWindow, QApplication, QLabel, QFileDialog, QAction,
                             QToolBar, QVBoxLayout, QWidget, QScrollArea, QMessageBox,
                             QInputDialog, QMenu, QRubberBand, QPushButton, QHBoxLayout)
from PyQt5.QtPrintSupport import QPrintDialog, QPrinter
from PyQt5.QtGui import QPixmap, QImage, QPainter, QPen, QColor
from PyQt5.QtCore import Qt, QPoint, QRect, QSize, QEvent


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


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Smart Photo Editor")
        self.processor = ImageProcessor()
        self.imageLabel = QLabel()
        self.scrollArea = QScrollArea()
        self.scrollArea.setWidget(self.imageLabel)
        self.setCentralWidget(self.scrollArea)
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

    def initUI(self):
        menubar = self.menuBar()

        # File menu
        fileMenu = menubar.addMenu("File")
        openAct = QAction("Open", self, triggered=self.openImage)
        saveAct = QAction("Save", self, triggered=self.saveImage)
        fileMenu.addAction(openAct)
        fileMenu.addAction(saveAct)

        # Edit menu
        editMenu = menubar.addMenu("Edit")
        resizeAct = QAction("Resize", self, triggered=self.resizeImage)
        drawAct = QAction("Draw", self, triggered=self.enableDrawMode)
        eraseAct = QAction("Erase", self, triggered=self.enableEraseMode)
        cropAct = QAction("Crop", self, triggered=self.enableCropMode)
        penToolAct = QAction("Pen Tool Crop", self, triggered=self.enablePenTool)
        
        # Undo/Redo actions
        undoAct = QAction("Undo", self, triggered=self.undo)
        undoAct.setShortcut("Ctrl+Z")
        redoAct = QAction("Redo", self, triggered=self.redo)
        redoAct.setShortcut("Ctrl+Y")
        
        editMenu.addActions([resizeAct, drawAct, eraseAct, cropAct, penToolAct, undoAct, redoAct])

        # Transform menu
        transformMenu = menubar.addMenu("Transform")
        rotateLAct = QAction("Rotate Left", self, triggered=lambda: self.applyTransform('rotateL'))
        rotateRAct = QAction("Rotate Right", self, triggered=lambda: self.applyTransform('rotateR'))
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
        printMenu = menubar.addMenu("Print")
        printMenu.addAction("Print Image", self.printImage)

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
        zoomInAct = QAction("Zoom In", self, triggered=self.zoomIn)
        zoomOutAct = QAction("Zoom Out", self, triggered=self.zoomOut)
        resetZoomAct = QAction("Reset Zoom", self, triggered=self.resetZoom)
        toolbar.addAction(zoomInAct)
        toolbar.addAction(zoomOutAct)
        toolbar.addAction(resetZoomAct)
        fitToWindowAct = QAction("Fit to Window", self, triggered=self.fitToWindow)
        fitToWindowAct.setShortcut("Ctrl+F")
        toolbar.addAction(fitToWindowAct)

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
            # Get original image dimensions
            h, w = self.processor.current.shape[:2]
            
            # Calculate new dimensions
            new_w = int(w * self._zoom)
            new_h = int(h * self._zoom)
            
            # Resize the image
            resized = cv2.resize(self.processor.current, (new_w, new_h))
            
            # Display the zoomed image
            rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
            bytesPerLine = 3 * new_w
            qImg = QImage(rgb.data, new_w, new_h, bytesPerLine, QImage.Format_RGB888)
            self.imageLabel.setPixmap(QPixmap.fromImage(qImg))
            self.imageLabel.adjustSize()
            
            # Redraw pen points if active
            if self.pen_tool_active and self.pen_points:
                self.updateImageWithPenPoints()

    def fitToWindow(self):
        """Fit the image to the current window size"""
        if self.processor.current is not None and self.imageLabel.pixmap():
            # Get the available space in the scroll area
            scroll_width = self.scrollArea.viewport().width()
            scroll_height = self.scrollArea.viewport().height()
            
            # Get the original image size
            pixmap = self.imageLabel.pixmap()
            img_width = pixmap.width()
            img_height = pixmap.height()
            
            # Calculate the scaling factor to fit the window
            scale = min(scroll_width / img_width, scroll_height / img_height)
            
            # Apply the scaling
            self._zoom = scale
            self._updateZoom()


    def undo(self):
        if self.processor.undo():
            self.showImage()
            # Reset pen tool if active
            if self.pen_tool_active:
                self.pen_points = []
                self.is_path_closed = False

    def redo(self):
        if self.processor.redo():
            self.showImage()

    def openImage(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open Image", "", "Image Files (*.png *.jpg *.bmp)")
        if path:
            self.processor.load(path)
            self.showImage()
            # Reset all tools
            self.resetAllTools()

    def saveImage(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save Image", "", "PNG Files (*.png);;JPEG Files (*.jpg)")
        if path:
            self.processor.save(path)

    def showImage(self):
        if self.processor.current is not None:
            rgb = cv2.cvtColor(self.processor.current, cv2.COLOR_BGR2RGB)
            h, w, ch = rgb.shape
            bytesPerLine = ch * w
            qImg = QImage(rgb.data, w, h, bytesPerLine, QImage.Format_RGB888)
            self.imageLabel.setPixmap(QPixmap.fromImage(qImg))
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
        # Reset pen tool if active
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

    def resetAllTools(self):
        # Disable all tools
        self._drawing = False
        self._cropMode = False
        self.pen_tool_active = False
        self.pen_points = []
        self.is_path_closed = False
        self.pen_tool_controls.hide()
        
        # Reset cursor
        self.imageLabel.setCursor(Qt.ArrowCursor)
        
        # Clear status bar
        self.statusBar().clearMessage()
    def printImage(self):
        printer = QPrinter()
        dialog = QPrintDialog(printer, self)
        if dialog.exec_() == QPrintDialog.Accepted:
            painter = QPainter(printer)
            if self.imageLabel.pixmap():
                self.imageLabel.pixmap().scaled(printer.pageRect().size(), Qt.KeepAspectRatio)
                self.imageLabel.render(painter)
            painter.end()

    def enableCropMode(self):
        self.resetAllTools()
        self._cropMode = True
        self.imageLabel.setCursor(Qt.CrossCursor)
        self.statusBar().showMessage("Crop Mode: Click and drag to select area")
        if self._rubberBand:
            self._rubberBand.hide()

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
        
        # Connect mouse events specifically for pen tool
        self.imageLabel.mousePressEvent = self.penToolMousePressEvent
        
        self.statusBar().showMessage("Pen Tool: Click to add points, click near first point to close")

    def penToolMousePressEvent(self, event):
        if not self.pen_tool_active or self.processor.current is None:
            return
            
        # Get mouse position
        pos = event.pos()
        
        # Convert to image coordinates (if image is scaled)
        pixmap_width = self.imageLabel.pixmap().width()
        pixmap_height = self.imageLabel.pixmap().height()
        
        # Calculate image placement within label
        label_width = self.imageLabel.width()
        label_height = self.imageLabel.height()
        
        # Calculate offset if image is centered in label
        x_offset = (label_width - pixmap_width) / 2 if label_width > pixmap_width else 0
        y_offset = (label_height - pixmap_height) / 2 if label_height > pixmap_height else 0
        
        # Adjust click position
        adjusted_x = (pos.x() - x_offset) * (self.processor.current.shape[1] / pixmap_width) if pixmap_width > 0 else 0
        adjusted_y = (pos.y() - y_offset) * (self.processor.current.shape[0] / pixmap_height) if pixmap_height > 0 else 0
        
        adjusted_pos = QPoint(int(adjusted_x), int(adjusted_y))
        
        # Check if clicking near the first point to close the path
        if len(self.pen_points) > 2:
            first_point = self.pen_points[0]
            distance = ((adjusted_pos.x() - first_point.x())**2 + (adjusted_pos.y() - first_point.y())**2)**0.5
            
            if distance < 10:  # Close the path if clicking within 10 pixels of first point
                self.completePenSelection()
                return
        
        # Add the point
        self.pen_points.append(adjusted_pos)
        self.undo_point_button.setEnabled(True)
        
        # Update display with points
        self.updateImageWithPenPoints()

    def updateImageWithPenPoints(self):
        if self.processor.current is None or not self.pen_points:
            return
            
        # Create a copy of current pixmap
        current_pixmap = self.imageLabel.pixmap()
        if current_pixmap is None:
            return
            
        pixmap_copy = QPixmap(current_pixmap)
        
        # Draw points and lines on the pixmap
        painter = QPainter(pixmap_copy)
        
        # Set pen for lines
        line_pen = QPen(QColor(255, 0, 0))
        line_pen.setWidth(2)
        painter.setPen(line_pen)
        
        # Scale points for display
        scale_x = pixmap_copy.width() / self.processor.current.shape[1]
        scale_y = pixmap_copy.height() / self.processor.current.shape[0]
        
        scaled_points = [QPoint(int(p.x() * scale_x), int(p.y() * scale_y)) for p in self.pen_points]
        
        # Draw lines connecting points
        for i in range(len(scaled_points) - 1):
            painter.drawLine(scaled_points[i], scaled_points[i + 1])
            
        # Draw line from last point to first point if path is closed
        if self.is_path_closed and len(scaled_points) > 2:
            painter.drawLine(scaled_points[-1], scaled_points[0])
            
        # Set pen for points
        point_pen = QPen(QColor(0, 0, 255))
        point_pen.setWidth(6)
        painter.setPen(point_pen)
        
        # Draw points
        for point in scaled_points:
            painter.drawEllipse(point, 5, 5)
            
        painter.end()
        
        # Set pixmap to label
        self.imageLabel.setPixmap(pixmap_copy)

    def undoPenLastPoint(self):
        if len(self.pen_points) > 0:
            self.pen_points.pop()
            
            if len(self.pen_points) == 0:
                self.undo_point_button.setEnabled(False)
                
            # Update display with remaining points
            self.showImage()  # Reset to clean image
            self.updateImageWithPenPoints()  # Draw remaining points

    def resetPenSelection(self):
        self.pen_points = []
        self.is_path_closed = False
        self.undo_point_button.setEnabled(False)
        self.showImage()  # Reset to clean image

    def completePenSelection(self):
        if len(self.pen_points) < 3:
            QMessageBox.warning(self, "Warning", "Please add at least 3 points to create a valid selection.")
            return
            
        self.is_path_closed = True
        
        # Update display with closed path
        self.updateImageWithPenPoints()
        
        # Apply the pen tool crop
        success = self.processor.apply_pen_tool_crop(self.pen_points)
        
        if success:
            # Show the cropped image
            self.showImage()
            
            # Reset pen tool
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
            # Let the pen tool handle this
            pass
        elif self._cropMode and event.button() == Qt.LeftButton:
            self._cropStart = event.pos()
            self._cropEnd = event.pos()
            if not self._rubberBand:
                self._rubberBand = QRubberBand(QRubberBand.Rectangle, self.imageLabel)
            self._rubberBand.setGeometry(QRect(self._cropStart, self._cropEnd))
            self._rubberBand.show()
        elif event.button() == Qt.LeftButton and self._drawing:
            self._lastPoint = event.pos()

    def mouseMoveEvent(self, event):
        if self.pen_tool_active:
            # Let the pen tool handle this
            pass
        elif self._cropMode and self._cropStart and self._rubberBand:
            self._cropEnd = event.pos()
            self._rubberBand.setGeometry(QRect(self._cropStart, self._cropEnd).normalized())
        elif (event.buttons() & Qt.LeftButton) and self._drawing:
            painter = QPainter(self.imageLabel.pixmap())
            pen = QPen(self._penColor, 4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            painter.setPen(pen)
            painter.drawLine(self._lastPoint, event.pos())
            self._lastPoint = event.pos()
            self.imageLabel.update()

    def mouseReleaseEvent(self, event):
        if self.pen_tool_active:
            # Let the pen tool handle this
            pass
        elif self._cropMode and event.button() == Qt.LeftButton and self._cropStart:
            self._cropEnd = event.pos()
            if self._rubberBand:
                self._rubberBand.hide()
            self.performCrop()
            self._cropMode = False
            self.imageLabel.setCursor(Qt.ArrowCursor)
            self.statusBar().clearMessage()
        elif event.button() == Qt.LeftButton and self._drawing:
            self._drawing = False
            # Save drawing to processor history
            if self.processor.current is not None:
                # Since we drew directly on the pixmap, we need to update the processor's current image
                # Create a temporary file and save the pixmap
                temp_file = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
                self.imageLabel.pixmap().save(temp_file.name)
                self.processor.current = cv2.imread(temp_file.name)
                temp_file.close()
                os.unlink(temp_file.name)
                self.processor._add_to_history()
    def performCrop(self):
        if not (self._cropStart and self._cropEnd):
            return
        
        rect = QRect(self._cropStart, self._cropEnd).normalized()
        x1, y1 = rect.x(), rect.y()
        x2, y2 = rect.x() + rect.width(), rect.y() + rect.height()
        
        pixmap = self.imageLabel.pixmap()
        if not pixmap:
            return

        qimage = pixmap.toImage()
        width = qimage.width()
        height = qimage.height()
        
        x1 = max(0, min(x1, width - 1))
        y1 = max(0, min(y1, height - 1))
        x2 = max(0, min(x2, width - 1))
        y2 = max(0, min(y2, height - 1))
        
        if x2 <= x1 or y2 <= y1:
            return

        cropped_width = x2 - x1
        cropped_height = y2 - y1
        cropped_qimg = QImage(cropped_width, cropped_height, QImage.Format_RGB32)
        
        painter = QPainter(cropped_qimg)
        painter.drawImage(0, 0, qimage, x1, y1, cropped_width, cropped_height)
        painter.end()
        
        cropped_pixmap = QPixmap.fromImage(cropped_qimg)
        self.imageLabel.setPixmap(cropped_pixmap)
        self.imageLabel.adjustSize()
        
        # Save to temporary file and read with OpenCV
        temp_file = tempfile.NamedTemporaryFile(suffix='.png''.jpeg''.jpg', delete=False)
        cropped_pixmap.save(temp_file.name)
        self.processor.current = cv2.imread(temp_file.name)
        temp_file.close()
        os.unlink(temp_file.name)
        self.processor._add_to_history()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self._cropMode and self._cropStart and self._cropEnd:
            painter = QPainter(self.imageLabel)
            pen = QPen(Qt.red, 1, Qt.DashLine)
            painter.setPen(pen)
            painter.setBrush(Qt.transparent)
            rect = QRect(self._cropStart, self._cropEnd)
            painter.drawRect(rect)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec_())