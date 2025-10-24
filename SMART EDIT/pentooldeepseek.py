import sys
import numpy as np
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QPushButton, QFileDialog, QLabel, QHBoxLayout)
from PyQt5.QtGui import QPixmap, QImage, QPainter, QPen, QColor, QPolygon
from PyQt5.QtCore import Qt, QPoint
import cv2
from PIL import Image, ImageQt


class PenToolApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pen Tool Image Cropper")
        self.setGeometry(100, 100, 800, 600)
        
        # Main widget and layout
        self.main_widget = QWidget()
        self.setCentralWidget(self.main_widget)
        self.layout = QVBoxLayout(self.main_widget)
        
        # Toolbar
        self.toolbar = QHBoxLayout()
        
        self.load_button = QPushButton("Load Image")
        self.load_button.clicked.connect(self.load_image)
        self.toolbar.addWidget(self.load_button)
        
        self.pen_button = QPushButton("Pen Tool")
        self.pen_button.clicked.connect(self.activate_pen_tool)
        self.toolbar.addWidget(self.pen_button)
        
        self.undo_button = QPushButton("Undo")
        self.undo_button.clicked.connect(self.undo_point)
        self.toolbar.addWidget(self.undo_button)
        
        self.done_button = QPushButton("Done")
        self.done_button.clicked.connect(self.finish_polygon)
        self.toolbar.addWidget(self.done_button)
        
        self.clear_button = QPushButton("Clear")
        self.clear_button.clicked.connect(self.clear_points)
        self.toolbar.addWidget(self.clear_button)
        
        self.layout.addLayout(self.toolbar)
        
        # Image display
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setStyleSheet("background-color: #333;")
        self.layout.addWidget(self.image_label)
        
        # State variables
        self.pen_active = False
        self.points = []
        self.original_image = None
        self.display_image = None
        
    def load_image(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open Image File", "", 
            "Image Files (*.png *.jpg *.jpeg *.bmp *.tif)")
        
        if file_path:
            # Load with OpenCV and convert to RGB
            self.original_image = cv2.imread(file_path)
            if self.original_image is not None:
                self.original_image = cv2.cvtColor(self.original_image, cv2.COLOR_BGR2RGB)
                self.display_image = self.original_image.copy()
                self.update_display()
                self.clear_points()
    
    def activate_pen_tool(self):
        if self.original_image is not None:
            self.pen_active = True
            self.points = []
            self.update_display()
    
    def undo_point(self):
        if self.points:
            self.points.pop()
            self.update_display()
    
    def clear_points(self):
        self.points = []
        self.pen_active = False
        if self.original_image is not None:
            self.display_image = self.original_image.copy()
            self.update_display()
    
    def finish_polygon(self):
        if len(self.points) >= 3:
            self.crop_image()
        self.pen_active = False
    
    def mousePressEvent(self, event):
        if self.pen_active and event.button() == Qt.LeftButton:
            # Convert mouse position to image coordinates
            pos = self.image_label.mapFrom(self, event.pos())
            img_rect = self.image_label.pixmap().rect()
            
            if img_rect.contains(pos):
                # Scale position to original image size
                scale_x = self.original_image.shape[1] / img_rect.width()
                scale_y = self.original_image.shape[0] / img_rect.height()
                
                x = int(pos.x() * scale_x)
                y = int(pos.y() * scale_y)
                
                # Check if we're clicking the first point to close the polygon
                if len(self.points) >= 3:
                    first_point = self.points[0]
                    distance = np.sqrt((x - first_point.x())**2 + (y - first_point.y())**2)
                    if distance < 10:  # Close enough to consider it the same point
                        self.finish_polygon()
                        return
                
                self.points.append(QPoint(x, y))
                self.update_display()
    
    def update_display(self):
        if self.original_image is None:
            return
            
        # Create a copy of the original to draw on
        self.display_image = self.original_image.copy()
        
        # Convert to QImage for drawing
        height, width, channel = self.display_image.shape
        bytes_per_line = 3 * width
        qimage = QImage(self.display_image.data, width, height, bytes_per_line, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(qimage)
        
        # Draw polygon if we have points
        if self.points:
            painter = QPainter(pixmap)
            painter.setPen(QPen(QColor(0, 255, 0), 2, Qt.SolidLine))
            
            # Draw lines between points
            for i in range(1, len(self.points)):
                painter.drawLine(self.points[i-1], self.points[i])
            
            # Draw connecting line if not closed
            if len(self.points) >= 2 and not (len(self.points) >= 3 and 
                                             self.points[-1] == self.points[0]):
                painter.drawLine(self.points[-1], self.points[0])
            
            # Draw points
            painter.setBrush(QColor(255, 0, 0))
            for point in self.points:
                painter.drawEllipse(point, 5, 5)
            
            painter.end()
        
        # Scale the pixmap to fit the label while maintaining aspect ratio
        self.image_label.setPixmap(pixmap.scaled(
            self.image_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
    
    def crop_image(self):
        if len(self.points) < 3 or self.original_image is None:
            return
            
        # Convert QPoints to a numpy array of points
        points = []
        for qpoint in self.points:
            points.append([qpoint.x(), qpoint.y()])
        points = np.array(points, dtype=np.int32)
        
        # Create a mask
        mask = np.zeros(self.original_image.shape[:2], dtype=np.uint8)
        cv2.fillPoly(mask, [points], 255)
        
        # Apply the mask
        result = cv2.bitwise_and(self.original_image, self.original_image, mask=mask)
        
        # Find the bounding rectangle of the polygon
        x, y, w, h = cv2.boundingRect(points)
        
        # Crop the image to the bounding rectangle
        cropped = result[y:y+h, x:x+w]
        
        # Create a new mask cropped to the same size
        cropped_mask = mask[y:y+h, x:x+w]
        
        # Make background transparent (for PNG) or white (for JPEG)
        # Here we'll make it transparent by adding an alpha channel
        if cropped.shape[2] == 3:  # No alpha channel
            cropped = cv2.cvtColor(cropped, cv2.COLOR_RGB2RGBA)
        
        # Set alpha channel based on mask
        cropped[:, :, 3] = cropped_mask
        
        # Save the result
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Cropped Image", "", 
            "PNG Files (*.png);;JPEG Files (*.jpg *.jpeg)", 
            options=options)
        
        if file_path:
            # Convert back to PIL for saving
            pil_image = Image.fromarray(cropped)
            pil_image.save(file_path)
            
            # Update display to show the cropped version
            self.display_image = cropped
            self.update_display()
    
    def resizeEvent(self, event):
        self.update_display()
        super().resizeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = PenToolApp()
    window.show()
    sys.exit(app.exec_())