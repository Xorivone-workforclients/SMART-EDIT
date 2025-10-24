import sys
import os
import cv2
import numpy as np
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, 
                            QLabel, QPushButton, QComboBox, QScrollArea, 
                            QWidget, QMessageBox, QFileDialog, QSizePolicy)
from PyQt5.QtGui import QPixmap, QImage
from PyQt5.QtCore import Qt, QBuffer, QIODevice
from PyQt5.QtPrintSupport import QPrinter
import tempfile
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter, A4

class PrintLayoutDialog(QDialog):
    def __init__(self, parent=None, images=None):
        super(PrintLayoutDialog, self).__init__(parent)
        self.setWindowTitle("Print Layout Builder")
        self.setMinimumSize(800, 600)
        
        # Store the original images
        self.images = images if images else []
        if not self.images:
            QMessageBox.warning(self, "Warning", "No images available for layout.")
            return
            
        # Current layout settings
        self.current_layout = "1x1"  # Default layout
        self.layout_image = None  # Combined layout image
        
        # Create UI components
        self.initUI()
        
        # Initial layout generation
        self.updateLayout()
        
    def initUI(self):
        main_layout = QVBoxLayout(self)
        
        # Controls section
        controls_layout = QHBoxLayout()
        
        # Layout selection
        layout_label = QLabel("Select Layout:")
        self.layout_combo = QComboBox()
        self.layout_combo.addItems(["1x1", "2x2", "3x3"])
        self.layout_combo.currentTextChanged.connect(self.updateLayout)
        
        controls_layout.addWidget(layout_label)
        controls_layout.addWidget(self.layout_combo)
        controls_layout.addStretch()
        
        # Preview section
        preview_label = QLabel("Layout Preview:")
        self.preview_scroll = QScrollArea()
        self.preview_scroll.setWidgetResizable(True)
        self.preview_label = QLabel()
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_scroll.setWidget(self.preview_label)
        
        # Buttons section
        buttons_layout = QHBoxLayout()
        
        self.export_jpg_btn = QPushButton("Export as JPG")
        self.export_jpg_btn.clicked.connect(self.exportAsJPG)
        
        self.export_pdf_btn = QPushButton("Export as PDF")
        self.export_pdf_btn.clicked.connect(self.exportAsPDF)
        
        self.print_btn = QPushButton("Print")
        self.print_btn.clicked.connect(self.printLayout)
        
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.reject)
        
        buttons_layout.addWidget(self.export_jpg_btn)
        buttons_layout.addWidget(self.export_pdf_btn)
        buttons_layout.addWidget(self.print_btn)
        buttons_layout.addWidget(self.cancel_btn)
        
        # Add all layouts to main layout
        main_layout.addLayout(controls_layout)
        main_layout.addWidget(preview_label)
        main_layout.addWidget(self.preview_scroll)
        main_layout.addLayout(buttons_layout)
        
    def updateLayout(self):
        """Create and display the combined layout image based on selected layout type"""
        self.current_layout = self.layout_combo.currentText()
        
        # Determine grid dimensions based on layout selection
        if self.current_layout == "1x1":
            rows, cols = 1, 1
        elif self.current_layout == "2x2":
            rows, cols = 2, 2
        elif self.current_layout == "3x3":
            rows, cols = 3, 3
        else:
            rows, cols = 1, 1
            
        # Calculate how many images to include (limit to grid size)
        num_images = min(len(self.images), rows * cols)
        
        # If no images available, show message
        if num_images == 0:
            self.preview_label.setText("No images available")
            self.layout_image = None
            return
            
        # Create the combined layout
        self.layout_image = self.createLayoutImage(rows, cols)
        
        # Convert OpenCV image to QPixmap for display
        pixmap = self.cvToQPixmap(self.layout_image)
        
        # Display the layout
        self.preview_label.setPixmap(pixmap)
        
    def createLayoutImage(self, rows, cols):
        """Create a combined image from individual images in a grid layout"""
        # Determine target size for individual images
        # Using a reasonable default size for the layout
        cell_width, cell_height = 500, 500
        
        # Create a white canvas for the combined layout
        canvas_width = cols * cell_width
        canvas_height = rows * cell_height
        combined_image = np.ones((canvas_height, canvas_width, 3), dtype=np.uint8) * 255
        
        # Add images to the canvas
        image_index = 0
        for row in range(rows):
            for col in range(cols):
                if image_index < len(self.images):
                    # Get current image
                    img = self.images[image_index].copy()
                    
                    # Convert to BGR if it's grayscale
                    if len(img.shape) == 2 or img.shape[2] == 1:
                        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
                    
                    # Calculate position on the canvas
                    x_offset = col * cell_width
                    y_offset = row * cell_height
                    
                    # Scale the image to fit the cell while maintaining aspect ratio
                    h, w = img.shape[:2]
                    aspect = w / h
                    
                    if aspect > 1:  # Wider than tall
                        new_w = cell_width - 20  # Padding
                        new_h = int(new_w / aspect)
                    else:  # Taller than wide or square
                        new_h = cell_height - 20  # Padding
                        new_w = int(new_h * aspect)
                    
                    resized_img = cv2.resize(img, (new_w, new_h))
                    
                    # Calculate position to center the image in its cell
                    x_center = x_offset + (cell_width - new_w) // 2
                    y_center = y_offset + (cell_height - new_h) // 2
                    
                    # Place the image on the canvas
                    combined_image[y_center:y_center + new_h, x_center:x_center + new_w] = resized_img
                    
                    # Add a border around the image
                    cv2.rectangle(combined_image, 
                                 (x_center-2, y_center-2), 
                                 (x_center + new_w+2, y_center + new_h+2), 
                                 (0, 0, 0), 1)
                    
                    image_index += 1
        
        return combined_image
    
    def cvToQPixmap(self, cv_img):
        """Convert OpenCV image to QPixmap"""
        if cv_img is None:
            return QPixmap()
            
        # Convert from BGR to RGB for Qt
        rgb_image = cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_image.shape
        bytes_per_line = ch * w
        
        # Convert to QImage
        q_img = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format_RGB888)
        
        return QPixmap.fromImage(q_img)
        
    def exportAsJPG(self):
        """Export the layout as JPG file"""
        if self.layout_image is None:
            QMessageBox.warning(self, "Warning", "No layout to export")
            return
            
        # Get the file path from user
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Layout as JPG", "", "JPEG Files (*.jpg);;All Files (*)"
        )
        
        if file_path:
            # Add extension if not present
            if not file_path.lower().endswith('.jpg'):
                file_path += '.jpg'
                
            # Save the image
            try:
                cv2.imwrite(file_path, self.layout_image)
                QMessageBox.information(self, "Success", f"Layout saved to {file_path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to save layout: {str(e)}")
    
    def exportAsPDF(self):
        """Export the layout as PDF file"""
        if self.layout_image is None:
            QMessageBox.warning(self, "Warning", "No layout to export")
            return
            
        # Get the file path from user
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Layout as PDF", "", "PDF Files (*.pdf);;All Files (*)"
        )
        
        if file_path:
            # Add extension if not present
            if not file_path.lower().endswith('.pdf'):
                file_path += '.pdf'
                
            try:
                # First save the image to a temporary file
                temp_jpg = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
                temp_jpg.close()
                cv2.imwrite(temp_jpg.name, self.layout_image)
                
                # Create PDF with ReportLab
                c = canvas.Canvas(file_path, pagesize=A4)
                
                # Calculate scaling to fit on A4
                a4_w, a4_h = A4
                img_h, img_w = self.layout_image.shape[:2]
                
                # Scale image to fit A4 with margins
                margin = 50  # points (1/72 inch)
                available_w = a4_w - 2 * margin
                available_h = a4_h - 2 * margin
                
                # Calculate scale factor
                width_ratio = available_w / img_w
                height_ratio = available_h / img_h
                scale = min(width_ratio, height_ratio)
                
                new_w = img_w * scale
                new_h = img_h * scale
                
                # Center image on page
                x_offset = (a4_w - new_w) / 2
                y_offset = (a4_h - new_h) / 2
                
                # Draw the image
                c.drawImage(temp_jpg.name, x_offset, y_offset, width=new_w, height=new_h)
                c.save()
                
                # Clean up temporary file
                os.unlink(temp_jpg.name)
                
                QMessageBox.information(self, "Success", f"Layout saved to {file_path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to create PDF: {str(e)}")
    
    def printLayout(self):
        """Print the layout using os.startfile"""
        if self.layout_image is None:
            QMessageBox.warning(self, "Warning", "No layout to print")
            return
            
        try:
            # Create a temporary file for printing
            temp_file = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
            temp_path = temp_file.name
            temp_file.close()
            
            # Save the layout image to the temporary file
            cv2.imwrite(temp_path, self.layout_image)
            
            # Use os.startfile to print
            os.startfile(temp_path, "print")
            
            # The file shouldn't be deleted right away as the print process needs it
            # We could implement a cleanup mechanism with a timer, but that's beyond
            # the scope of this example
            
            QMessageBox.information(self, "Printing", 
                                   "Layout sent to printer. The Windows print dialog should appear.")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to print: {str(e)}")


# Example usage:
if __name__ == "__main__":
    from PyQt5.QtWidgets import QApplication
    
    # Create some test images
    test_images = []
    # Create a red square image
    red_img = np.zeros((300, 300, 3), dtype=np.uint8)
    red_img[:, :] = (0, 0, 255)  # BGR format
    test_images.append(red_img)
    
    # Create a green square image
    green_img = np.zeros((300, 300, 3), dtype=np.uint8)
    green_img[:, :] = (0, 255, 0)  # BGR format
    test_images.append(green_img)
    
    # Create a blue square image
    blue_img = np.zeros((300, 300, 3), dtype=np.uint8)
    blue_img[:, :] = (255, 0, 0)  # BGR format
    test_images.append(blue_img)
    
    # Create a yellow square image
    yellow_img = np.zeros((300, 300, 3), dtype=np.uint8)
    yellow_img[:, :] = (0, 255, 255)  # BGR format
    test_images.append(yellow_img)
    
    app = QApplication(sys.argv)
    dialog = PrintLayoutDialog(images=test_images)
    dialog.exec_()
    sys.exit(app.exec_())