import sys
import cv2
import numpy as np
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QPushButton, 
                             QVBoxLayout, QHBoxLayout, QFileDialog, QLabel, 
                             QMessageBox)
from PyQt5.QtGui import QPixmap, QPainter, QPen, QColor, QImage
from PyQt5.QtCore import Qt, QPoint


class PenToolApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.initUI()
        
        # Image and drawing variables
        self.image = None
        self.original_image = None
        self.points = []
        self.is_drawing = False
        self.is_path_closed = False
        self.cropped_image = None
        
    def initUI(self):
        # Set window properties
        self.setWindowTitle('Pen Tool Image Cropper')
        self.setGeometry(100, 100, 800, 600)
        
        # Create central widget and layout
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        
        main_layout = QVBoxLayout(self.central_widget)
        
        # Create buttons layout
        button_layout = QHBoxLayout()
        
        # Create buttons
        self.load_button = QPushButton('Load Image')
        self.pen_button = QPushButton('Pen Tool')
        self.done_button = QPushButton('Done')
        self.undo_button = QPushButton('Undo')
        self.save_button = QPushButton('Save Cropped Image')
        self.reset_button = QPushButton('Reset')
        
        # Connect buttons to functions
        self.load_button.clicked.connect(self.load_image)
        self.pen_button.clicked.connect(self.activate_pen_tool)
        self.done_button.clicked.connect(self.complete_selection)
        self.undo_button.clicked.connect(self.undo_last_point)
        self.save_button.clicked.connect(self.save_cropped_image)
        self.reset_button.clicked.connect(self.reset_selection)
        
        # Add buttons to layout
        button_layout.addWidget(self.load_button)
        button_layout.addWidget(self.pen_button)
        button_layout.addWidget(self.done_button)
        button_layout.addWidget(self.undo_button)
        button_layout.addWidget(self.save_button)
        button_layout.addWidget(self.reset_button)
        
        # Create image display area
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setMinimumSize(600, 450)
        self.image_label.setStyleSheet("border: 1px solid black;")
        
        # Add mouse event handling to image label
        self.image_label.mousePressEvent = self.mouse_press_event
        
        # Add widgets to main layout
        main_layout.addLayout(button_layout)
        main_layout.addWidget(self.image_label)
        
        # Initial button states
        self.pen_button.setEnabled(False)
        self.done_button.setEnabled(False)
        self.undo_button.setEnabled(False)
        self.save_button.setEnabled(False)
        self.reset_button.setEnabled(False)
        
    def load_image(self):
        # Open file dialog to select an image
        file_path, _ = QFileDialog.getOpenFileName(
            self, 'Open Image', '', 'Image Files (*.png *.jpg *.jpeg *.bmp)'
        )
        
        if file_path:
            # Load the image using OpenCV
            self.original_image = cv2.imread(file_path)
            if self.original_image is None:
                QMessageBox.critical(self, "Error", "Failed to load the image.")
                return
                
            # Convert BGR to RGB for display
            self.image = cv2.cvtColor(self.original_image, cv2.COLOR_BGR2RGB)
            
            # Display the image
            self.display_image(self.image)
            
            # Reset state and enable pen tool
            self.points = []
            self.is_drawing = False
            self.is_path_closed = False
            self.pen_button.setEnabled(True)
            self.reset_button.setEnabled(True)
            self.done_button.setEnabled(False)
            self.undo_button.setEnabled(False)
            self.save_button.setEnabled(False)
            
    def display_image(self, img, points=None):
        if img is None:
            return
            
        height, width, channel = img.shape
        bytes_per_line = 3 * width
        
        # Create QImage from numpy array
        q_img = QImage(img.data, width, height, bytes_per_line, QImage.Format_RGB888)
        
        # Create pixmap from QImage
        pixmap = QPixmap.fromImage(q_img)
        
        if points is not None and len(points) > 0:
            # Draw points and lines on the pixmap
            painter = QPainter(pixmap)
            
            # Set pen for lines
            line_pen = QPen(QColor(255, 0, 0))
            line_pen.setWidth(2)
            painter.setPen(line_pen)
            
            # Draw lines connecting points
            for i in range(len(points) - 1):
                painter.drawLine(points[i], points[i + 1])
                
            # Draw line from last point to first point if path is closed
            if self.is_path_closed and len(points) > 2:
                painter.drawLine(points[-1], points[0])
                
            # Set pen for points
            point_pen = QPen(QColor(0, 0, 255))
            point_pen.setWidth(6)
            painter.setPen(point_pen)
            
            # Draw points (using drawEllipse for better visibility)
            for point in points:
                painter.drawEllipse(point, 5, 5)
                
            painter.end()
        
        # Set pixmap to label and resize to fit
        self.image_label.setPixmap(pixmap.scaled(self.image_label.size(), 
                                                Qt.KeepAspectRatio, 
                                                Qt.SmoothTransformation))
        
    def activate_pen_tool(self):
        if self.image is not None:
            self.is_drawing = True
            self.points = []
            self.is_path_closed = False
            
            # Update button states
            self.done_button.setEnabled(True)
            self.undo_button.setEnabled(False)
            self.save_button.setEnabled(False)
            
            # Display image without points (fresh start)
            self.display_image(self.image.copy())
            
    def mouse_press_event(self, event):
        if not self.is_drawing or self.image is None:
            return
            
        # Get mouse position
        pos = event.pos()
        
        # Convert to image coordinates (if image is scaled)
        pixmap_width = self.image_label.pixmap().width()
        pixmap_height = self.image_label.pixmap().height()
        
        # Calculate image placement within label
        label_width = self.image_label.width()
        label_height = self.image_label.height()
        
        # Calculate offset if image is centered in label
        x_offset = (label_width - pixmap_width) / 2 if label_width > pixmap_width else 0
        y_offset = (label_height - pixmap_height) / 2 if label_height > pixmap_height else 0
        
        # Adjust click position
        adjusted_x = (pos.x() - x_offset) * (self.image.shape[1] / pixmap_width) if pixmap_width > 0 else 0
        adjusted_y = (pos.y() - y_offset) * (self.image.shape[0] / pixmap_height) if pixmap_height > 0 else 0
        
        adjusted_pos = QPoint(int(adjusted_x), int(adjusted_y))
        
        # Check if clicking near the first point to close the path
        if len(self.points) > 2:
            first_point = self.points[0]
            distance = ((adjusted_pos.x() - first_point.x())**2 + (adjusted_pos.y() - first_point.y())**2)**0.5
            
            if distance < 10:  # Close the path if clicking within 10 pixels of first point
                self.complete_selection()
                return
        
        # Add the point
        self.points.append(adjusted_pos)
        self.undo_button.setEnabled(True)
        
        # Create a copy of the image to draw on
        display_image = self.image.copy()
        
        # Display the image with points
        self.display_image(display_image, self.points)
        
    def complete_selection(self):
        if len(self.points) < 3:
            QMessageBox.warning(self, "Warning", "Please add at least 3 points to create a valid selection.")
            return
            
        self.is_drawing = False
        self.is_path_closed = True
        
        # Update UI
        self.display_image(self.image.copy(), self.points)
        
        # Crop the image
        self.crop_image()
        
        # Update button states
        self.done_button.setEnabled(False)
        self.save_button.setEnabled(True)
        self.pen_button.setEnabled(True)
        
    def crop_image(self):
        if self.image is None or len(self.points) < 3:
            return
            
        try:
            # Create a blank mask
            mask = np.zeros(self.image.shape[:2], dtype=np.uint8)
            
            # Convert QPoint objects to a numpy array of points
            # Ensure points are within image boundaries
            height, width = self.image.shape[:2]
            points_array = []
            for p in self.points:
                x = max(0, min(p.x(), width - 1))
                y = max(0, min(p.y(), height - 1))
                points_array.append([x, y])
            
            points_array = np.array(points_array, dtype=np.int32)
            
            # Draw filled polygon on the mask
            cv2.fillPoly(mask, [points_array], 255)
            
            # Apply the mask to the original image
            masked_image = cv2.bitwise_and(self.image, self.image, mask=mask)
            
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
                self.cropped_image = np.where(
                    np.repeat(cropped_mask[:, :, np.newaxis], 3, axis=2) > 0,
                    cropped,
                    white_bg
                )
                
                # Display the cropped image
                self.display_image(self.cropped_image)
            else:
                QMessageBox.warning(self, "Warning", "Invalid selection area. Please try again.")
                self.cropped_image = None
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to crop image: {str(e)}")
            self.cropped_image = None
        
    def undo_last_point(self):
        if len(self.points) > 0:
            self.points.pop()
            
            if len(self.points) == 0:
                self.undo_button.setEnabled(False)
                
            # Redisplay image with remaining points
            self.display_image(self.image.copy(), self.points)
            
    def save_cropped_image(self):
        if self.cropped_image is None:
            QMessageBox.warning(self, "Warning", "No cropped image to save.")
            return
            
        # Open file dialog to select save location
        file_path, _ = QFileDialog.getSaveFileName(
            self, 'Save Cropped Image', '', 'Image Files (*.png *.jpg *.jpeg *.bmp)'
        )
        
        if file_path:
            try:
                # Convert RGB to BGR for OpenCV saving
                save_image = cv2.cvtColor(self.cropped_image, cv2.COLOR_RGB2BGR)
                cv2.imwrite(file_path, save_image)
                QMessageBox.information(self, "Success", "Image saved successfully!")
            except cv2.error:
                # Fallback if cropped_image is invalid
                QMessageBox.critical(self, "Error", "Failed to save the image. Please try cropping again.")
                # Reset the cropped image
                self.cropped_image = None
            
    def reset_selection(self):
        if self.original_image is not None:
            # Reset to original image
            self.image = cv2.cvtColor(self.original_image, cv2.COLOR_BGR2RGB)
            self.display_image(self.image)
            
            # Reset state
            self.points = []
            self.is_drawing = False
            self.is_path_closed = False
            self.cropped_image = None
            
            # Update button states
            self.pen_button.setEnabled(True)
            self.done_button.setEnabled(False)
            self.undo_button.setEnabled(False)
            self.save_button.setEnabled(False)


if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = PenToolApp()
    window.show()
    sys.exit(app.exec_())