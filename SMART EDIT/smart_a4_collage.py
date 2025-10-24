# # smart_a4_collage.py
# import sys, os, cv2, numpy as np
# from PyQt5.QtWidgets import (QDialog, QLabel, QPushButton, QVBoxLayout, QHBoxLayout,
#                              QFileDialog, QApplication, QScrollArea, QMessageBox,
#                              QComboBox, QSpinBox, QFormLayout, QDialogButtonBox)
# from PyQt5.QtGui import QPixmap, QImage
# from PyQt5.QtCore import Qt, QSize, pyqtSignal, QPoint
# from fpdf import FPDF

# # ====== Clickable QLabel to capture mouse clicks ======
# class ClickableLabel(QLabel):
#     clicked = pyqtSignal(QPoint)

#     def mousePressEvent(self, event):
#         if event.button() == Qt.LeftButton:
#             self.clicked.emit(event.pos())


# # ====== Dialog to resize/move an individual image ======
# class TransformDialog(QDialog):
#     def __init__(self, img_data, parent=None):
#         super().__init__(parent)
#         self.setWindowTitle("Transform Image")
#         self.setFixedSize(300, 200)
#         self.img_data = img_data

#         layout = QFormLayout()

#         self.xSpin = QSpinBox()
#         self.ySpin = QSpinBox()
#         self.wSpin = QSpinBox()
#         self.hSpin = QSpinBox()

#         self.xSpin.setMaximum(3000)
#         self.ySpin.setMaximum(3000)
#         self.wSpin.setMaximum(3000)
#         self.hSpin.setMaximum(3000)

#         self.xSpin.setValue(img_data['x'])
#         self.ySpin.setValue(img_data['y'])
#         self.wSpin.setValue(img_data['w'])
#         self.hSpin.setValue(img_data['h'])

#         layout.addRow("X Position:", self.xSpin)
#         layout.addRow("Y Position:", self.ySpin)
#         layout.addRow("Width:", self.wSpin)
#         layout.addRow("Height:", self.hSpin)

#         buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
#         buttons.accepted.connect(self.accept)
#         buttons.rejected.connect(self.reject)

#         layout.addWidget(buttons)
#         self.setLayout(layout)

#     def get_values(self):
#         return {
#             'x': self.xSpin.value(),
#             'y': self.ySpin.value(),
#             'w': self.wSpin.value(),
#             'h': self.hSpin.value()
#         }


# # ====== Main Smart A4 Collage Dialog ======
# class SmartA4CollageDialog(QDialog):
#     def __init__(self, image_list):
#         super().__init__()
#         self.setWindowTitle("Smart A4 Collage Layout")
#         self.resize(900 , 600)
#         self.image_list = image_list
#         self.image_data = []  # store info for each image


#         self.previewLabel = ClickableLabel()
#         self.previewLabel.clicked.connect(self.handle_image_click)
#         self.previewLabel.setAlignment(Qt.AlignCenter)
#         self.previewLabel.setScaledContents(False)

#         self.scrollArea = QScrollArea()
#         self.scrollArea.setWidgetResizable(True)
#         self.scrollArea.setWidget(self.previewLabel)

#         self.exportPngBtn = QPushButton("Export as PNG")
#         self.exportPngBtn.clicked.connect(self.export_as_png)

#         self.exportPdfBtn = QPushButton("Export as PDF")
#         self.exportPdfBtn.clicked.connect(self.export_as_pdf)

#         self.printBtn = QPushButton("Print Layout")
#         self.printBtn.clicked.connect(self.print_layout)

#         self.layoutModeBox = QComboBox()
#         self.layoutModeBox.addItems(["Default Collage", "Stack Vertically","stack horizontally", "Wallet (4)", "Wallet (9)", "Grid 4x4"])
#         self.layoutModeBox.currentIndexChanged.connect(self.generate_collage)

#         btnLayout = QHBoxLayout()
#         btnLayout.addWidget(self.layoutModeBox)
#         btnLayout.addWidget(self.exportPngBtn)
#         btnLayout.addWidget(self.exportPdfBtn)
#         btnLayout.addWidget(self.printBtn)

#         mainLayout = QVBoxLayout()
#         mainLayout.addWidget(self.scrollArea)
#         mainLayout.addLayout(btnLayout)

#         self.setLayout(mainLayout)
#         self.generate_collage()

#     def generate_collage(self):
#         mode = self.layoutModeBox.currentText()
#         a4_width_px = 2480
#         a4_height_px = 3508
#         padding = 40
#         self.image_data = []
#         canvas = np.ones((a4_height_px, a4_width_px, 3), dtype=np.uint8) * 255

#         if mode == "Stack Vertically":
#             y = padding
#             for idx, img in enumerate(self.image_list):
#                 scale = (a4_width_px - 2*padding) / img.shape[1]
#                 new_w = int(img.shape[1] * scale)
#                 new_h = int(img.shape[0] * scale)
#                 resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)
#                 if y + new_h > a4_height_px:
#                     break
#                 canvas[y:y+new_h, padding:padding+new_w] = resized
#                 self.image_data.append({"index": idx, "x": padding, "y": y, "w": new_w, "h": new_h, "image": img})
#                 y += new_h + padding

#         elif mode == "stack horizontally":
#             x = padding
#             for idx, img in enumerate(self.image_list):
#                 scale = (a4_height_px - 2*padding) / img.shape[0]
#                 new_w = int(img.shape[1] * scale)
#                 new_h = int(img.shape[0] * scale)
#                 resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)
#                 if x + new_w > a4_width_px:
#                     break
#                 canvas[padding:padding+new_h, x:x+new_w] = resized
#                 self.image_data.append({"index": idx, "x": x, "y": padding, "w": new_w, "h": new_h, "image": img})
#                 x += new_w + padding

#         elif mode == "Wallet (4)":
#             cell_w = (a4_width_px - 3*padding) // 2
#             cell_h = (a4_height_px - 3*padding) // 2
#             idx = 0
#             for row in range(2):
#                 for col in range(2):
#                     if idx >= len(self.image_list):
#                         break
#                     img = self.image_list[idx]
#                     scale = min(cell_w / img.shape[1], cell_h / img.shape[0])
#                     new_w, new_h = int(img.shape[1]*scale), int(img.shape[0]*scale)
#                     resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)
#                     x = padding + col*(cell_w + padding) + (cell_w - new_w)//2
#                     y = padding + row*(cell_h + padding) + (cell_h - new_h)//2
#                     canvas[y:y+new_h, x:x+new_w] = resized
#                     self.image_data.append({"index": idx, "x": x, "y": y, "w": new_w, "h": new_h, "image": img})
#                     idx += 1

#         elif mode == "Wallet (9)":
#             cell_w = (a4_width_px - 4*padding) // 3
#             cell_h = (a4_height_px - 4*padding) // 3
#             idx = 0
#             for row in range(3):
#                 for col in range(3):
#                     if idx >= len(self.image_list):
#                         break
#                     img = self.image_list[idx]
#                     scale = min(cell_w / img.shape[1], cell_h / img.shape[0])
#                     new_w, new_h = int(img.shape[1]*scale), int(img.shape[0]*scale)
#                     resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)
#                     x = padding + col*(cell_w + padding) + (cell_w - new_w)//2
#                     y = padding + row*(cell_h + padding) + (cell_h - new_h)//2
#                     canvas[y:y+new_h, x:x+new_w] = resized
#                     self.image_data.append({"index": idx, "x": x, "y": y, "w": new_w, "h": new_h, "image": img})
#                     idx += 1


#         elif mode == "Grid 4x4":
#             cell_w = (a4_width_px - 5*padding) // 4
#             cell_h = (a4_height_px - 5*padding) // 4
#             idx = 0
#             for row in range(4):
#                 for col in range(4):
#                     if idx >= len(self.image_list):
#                         break
#                     img = self.image_list[idx]
#                     scale = min(cell_w / img.shape[1], cell_h / img.shape[0])
#                     new_w, new_h = int(img.shape[1]*scale), int(img.shape[0]*scale)
#                     resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)
#                     x = padding + col*(cell_w + padding) + (cell_w - new_w)//2
#                     y = padding + row*(cell_h + padding) + (cell_h - new_h)//2
#                     canvas[y:y+new_h, x:x+new_w] = resized
#                     self.image_data.append({"index": idx, "x": x, "y": y, "w": new_w, "h": new_h, "image": img})
#                     idx += 1

#         else:  # Default Collage Mode
#             sorted_images = sorted([(i, img) for i, img in enumerate(self.image_list)],
#                                    key=lambda pair: pair[1].shape[0]*pair[1].shape[1], reverse=True)
#             left_width = int(a4_width_px * 0.6)
#             right_width = a4_width_px - left_width - 2 * padding
#             if sorted_images:
#                 idx0, left_img = sorted_images[0]
#                 lh, lw = left_img.shape[:2]
#                 scale = min((a4_height_px - 2*padding) / lh, left_width / lw)
#                 new_lw, new_lh = int(lw * scale), int(lh * scale)
#                 resized_left = cv2.resize(left_img, (new_lw, new_lh), interpolation=cv2.INTER_AREA)
#                 canvas[padding:padding+new_lh, padding:padding+new_lw] = resized_left
#                 self.image_data.append({"index": idx0, "x": padding, "y": padding, "w": new_lw, "h": new_lh, "image": left_img})

#                 right_x = left_width + 2 * padding
#                 right_y = padding
#                 for idx, img in sorted_images[1:]:
#                     ih, iw = img.shape[:2]
#                     max_rh = (a4_height_px - 3 * padding) // 2
#                     scale = min(max_rh / ih, right_width / iw)
#                     nw, nh = int(iw * scale), int(ih * scale)
#                     resized = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA)
#                     if right_y + nh > a4_height_px:
#                         break
#                     canvas[right_y:right_y+nh, right_x:right_x+nw] = resized
#                     self.image_data.append({"index": idx, "x": right_x, "y": right_y, "w": nw, "h": nh, "image": img})
#                     right_y += nh + padding

#         self.layout_image = canvas
#         rgb = cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB)
#         h, w, ch = rgb.shape
#         qImg = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888)
#         pixmap = QPixmap.fromImage(qImg)
#         self.previewLabel.setPixmap(pixmap.scaled(
#             self.scrollArea.viewport().width(),
#             self.scrollArea.viewport().height(),
#             Qt.KeepAspectRatio,
#             Qt.SmoothTransformation
#         ))

#     def handle_image_click(self, pos):
#         if self.layout_image is None or not self.image_data:
#             return

#         pixmap = self.previewLabel.pixmap()
#         if pixmap is None:
#             return

#         scale_x = self.layout_image.shape[1] / pixmap.width()
#         scale_y = self.layout_image.shape[0] / pixmap.height()

#         click_x = int(pos.x() * scale_x)
#         click_y = int(pos.y() * scale_y)
#         print(f"Clicked at: ({click_x}, {click_y})")

#         for img_data in self.image_data:
#             x, y, w, h = img_data["x"], img_data["y"], img_data["w"], img_data["h"]
#             if x <= click_x <= x + w and y <= click_y <= y + h:
#                 dlg = TransformDialog(img_data)
#                 if dlg.exec_():
#                     img_data.update(dlg.get_values())
#                     self.reapply_manual_layout()
#                 break

#     def reapply_manual_layout(self):
#         a4_width_px, a4_height_px = 2480, 3508
#         canvas = np.ones((a4_height_px, a4_width_px, 3), dtype=np.uint8) * 255
#         for data in self.image_data:
#             x, y, w, h = data["x"], data["y"], data["w"], data["h"]
#             img = cv2.resize(data["image"], (w, h), interpolation=cv2.INTER_AREA)
#             canvas[y:y+h, x:x+w] = img
#         self.layout_image = canvas
#         rgb = cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB)
#         qImg = QImage(rgb.data, canvas.shape[1], canvas.shape[0], canvas.shape[1]*3, QImage.Format_RGB888)
#         pixmap = QPixmap.fromImage(qImg)
#         self.previewLabel.setPixmap(pixmap.scaled(
#             self.scrollArea.viewport().width(),
#             self.scrollArea.viewport().height(),
#             Qt.KeepAspectRatio,
#             Qt.SmoothTransformation
#         ))

#     def export_as_png(self):
#         if self.layout_image is not None:
#             filename = "a4_collage_output.png"
#             cv2.imwrite(filename, self.layout_image, [int(cv2.IMWRITE_PNG_COMPRESSION), 0])
#             QMessageBox.information(self, "Export", f"Saved as {filename}")

            
#     def export_as_pdf(self):
#         if self.layout_image is not None:
#             image_path = "a4_collage_output.png"
#             pdf_path = "a4_collage_output.pdf"
#             cv2.imwrite(image_path, self.layout_image)
#             h, w, _ = self.layout_image.shape
#             pdf = FPDF(unit="pt", format=[w, h])
#             pdf.add_page()
#             pdf.image(image_path, 0, 0)
#             pdf.output(pdf_path)
#             QMessageBox.information(self, "Export", f"Saved as {pdf_path}")
            
#     def print_layout(self):
#         if self.layout_image is not None:
#             temp_path = os.path.abspath("a4_collage_output.png")
#             cv2.imwrite(temp_path, self.layout_image)
#             try:
#                 os.startfile(temp_path, "print")
#             except Exception as e:
#                 QMessageBox.critical(self, "Error", f"Failed to print: {str(e)}")

# if __name__ == '__main__':
#     app = QApplication(sys.argv)
#     files, _ = QFileDialog.getOpenFileNames(None, "Select Images", "", "Image Files (*.png *.jpg *.jpeg *.bmp)")
#     images = [cv2.imread(f) for f in files if os.path.exists(f)]
#     images = [img for img in images if img is not None]

#     if images:
#         dlg = SmartA4CollageDialog(images)
#         dlg.exec_()
#     else:
#         QMessageBox.critical(None, "No Images", "No valid images selected.")

#     sys.exit(app.exec_())

import sys, os, cv2, numpy as np
from PyQt5.QtWidgets import (QDialog, QLabel, QPushButton, QVBoxLayout, QHBoxLayout,
                             QFileDialog, QApplication, QScrollArea, QMessageBox,
                             QComboBox, QSpinBox, QFormLayout, QDialogButtonBox)
from PyQt5.QtGui import QPixmap, QImage, QPainter, QPen, QCursor
from PyQt5.QtCore import Qt, QSize, pyqtSignal, QPoint, QRect
from fpdf import FPDF

# ====== Interactive QLabel for image manipulation ======
class InteractiveLabel(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        
        # Manipulation variables
        self.dragging = False
        self.resizing = False
        self.selected_image = None
        self.drag_start_pos = None
        self.image_start_pos = None
        self.resize_handle = None
        self.cursor_margin = 10
        self.handle_size = 10
        
        # Relative to rendered image position
        self.image_offset_x = 0
        self.image_offset_y = 0
        
        # Parent reference and scaling factors
        self.parent_dialog = None
        self.scale_x = 1.0
        self.scale_y = 1.0

    def set_parent_dialog(self, dialog):
        self.parent_dialog = dialog
    
    def update_scale_factors(self):
        if self.parent_dialog and self.parent_dialog.layout_image is not None and self.pixmap() is not None:
            pixmap = self.pixmap()
            self.scale_x = self.parent_dialog.layout_image.shape[1] / pixmap.width()
            self.scale_y = self.parent_dialog.layout_image.shape[0] / pixmap.height()
            
    def get_handle_cursor(self, handle):
        """Return the appropriate cursor for each resize handle"""
        if handle in ["top-left", "bottom-right"]:
            return Qt.SizeFDiagCursor
        elif handle in ["top-right", "bottom-left"]:
            return Qt.SizeBDiagCursor
        elif handle in ["left", "right"]:
            return Qt.SizeHorCursor
        elif handle in ["top", "bottom"]:
            return Qt.SizeVerCursor
        return Qt.ArrowCursor
        
    def get_resize_handle(self, pos, rect):
        """Determine if position is on a resize handle"""
        margin = self.cursor_margin
        x, y = pos.x(), pos.y()
        
        if abs(x - rect.left()) <= margin:
            if abs(y - rect.top()) <= margin:
                return "top-left"
            elif abs(y - rect.bottom()) <= margin:
                return "bottom-left"
            else:
                return "left"
        elif abs(x - rect.right()) <= margin:
            if abs(y - rect.top()) <= margin:
                return "top-right"
            elif abs(y - rect.bottom()) <= margin:
                return "bottom-right"
            else:
                return "right"
        elif abs(y - rect.top()) <= margin:
            return "top"
        elif abs(y - rect.bottom()) <= margin:
            return "bottom"
        return None

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.parent_dialog:
            self.update_scale_factors()
            pos = event.pos()
            
            # First check if we're on a handle of the selected image
            if self.selected_image is not None:
                img_data = self.parent_dialog.image_data[self.selected_image]
                img_rect = self.transform_rect_to_display(
                    QRect(img_data["x"], img_data["y"], img_data["w"], img_data["h"])
                )
                
                handle = self.get_resize_handle(pos, img_rect)
                if handle:
                    self.resizing = True
                    self.resize_handle = handle
                    self.drag_start_pos = pos
                    return
                
                # If not on a handle, check if inside the selected image
                if img_rect.contains(pos):
                    self.dragging = True
                    self.drag_start_pos = pos
                    self.image_start_pos = QPoint(img_data["x"], img_data["y"])
                    return
            
            # Check if clicking on any image
            for idx, img_data in enumerate(self.parent_dialog.image_data):
                img_rect = self.transform_rect_to_display(
                    QRect(img_data["x"], img_data["y"], img_data["w"], img_data["h"])
                )
                
                if img_rect.contains(pos):
                    self.selected_image = idx
                    self.dragging = True
                    self.drag_start_pos = pos
                    self.image_start_pos = QPoint(img_data["x"], img_data["y"])
                    self.parent_dialog.reapply_manual_layout()  # Redraw with selection
                    return
            
            # If clicked nowhere, deselect
            if self.selected_image is not None:
                self.selected_image = None
                self.parent_dialog.reapply_manual_layout()

    def mouseMoveEvent(self, event):
        if not self.parent_dialog or not self.pixmap():
            return

        self.update_scale_factors()
        pos = event.pos()
        
        # Handle dragging
        if self.dragging and self.selected_image is not None:
            delta_x = pos.x() - self.drag_start_pos.x()
            delta_y = pos.y() - self.drag_start_pos.y()
            
            # Convert to original image coordinates
            delta_x_orig = int(delta_x * self.scale_x)
            delta_y_orig = int(delta_y * self.scale_y)
            
            # Update image position
            img_data = self.parent_dialog.image_data[self.selected_image]
            img_data["x"] = self.image_start_pos.x() + delta_x_orig
            img_data["y"] = self.image_start_pos.y() + delta_y_orig
            
            # Apply boundaries to keep image on canvas
            canvas_w = self.parent_dialog.layout_image.shape[1]
            canvas_h = self.parent_dialog.layout_image.shape[0]
            
            img_data["x"] = max(0, min(img_data["x"], canvas_w - img_data["w"]))
            img_data["y"] = max(0, min(img_data["y"], canvas_h - img_data["h"]))
            
            self.parent_dialog.reapply_manual_layout()
            return
            
        # Handle resizing
        elif self.resizing and self.selected_image is not None:
            img_data = self.parent_dialog.image_data[self.selected_image]
            original_ratio = img_data["image"].shape[1] / img_data["image"].shape[0]
            
            delta_x = int((pos.x() - self.drag_start_pos.x()) * self.scale_x)
            delta_y = int((pos.y() - self.drag_start_pos.y()) * self.scale_y)
            
            x, y, w, h = img_data["x"], img_data["y"], img_data["w"], img_data["h"]
            
            # Apply resize based on which handle is being dragged
            if self.resize_handle == "bottom-right":
                new_w = max(50, w + delta_x)
                new_h = max(50, h + delta_y)
                img_data["w"] = new_w
                img_data["h"] = new_h
                
            elif self.resize_handle == "bottom-left":
                new_w = max(50, w - delta_x)
                new_h = max(50, h + delta_y)
                img_data["x"] = x + delta_x
                img_data["w"] = new_w
                img_data["h"] = new_h
                
            elif self.resize_handle == "top-right":
                new_w = max(50, w + delta_x)
                new_h = max(50, h - delta_y)
                img_data["y"] = y + delta_y
                img_data["w"] = new_w
                img_data["h"] = new_h
                
            elif self.resize_handle == "top-left":
                new_w = max(50, w - delta_x)
                new_h = max(50, h - delta_y)
                img_data["x"] = x + delta_x
                img_data["y"] = y + delta_y
                img_data["w"] = new_w
                img_data["h"] = new_h
                
            elif self.resize_handle == "right":
                new_w = max(50, w + delta_x)
                img_data["w"] = new_w
                
            elif self.resize_handle == "left":
                new_w = max(50, w - delta_x)
                img_data["x"] = x + delta_x
                img_data["w"] = new_w
                
            elif self.resize_handle == "bottom":
                new_h = max(50, h + delta_y)
                img_data["h"] = new_h
                
            elif self.resize_handle == "top":
                new_h = max(50, h - delta_y)
                img_data["y"] = y + delta_y
                img_data["h"] = new_h
            
            self.drag_start_pos = pos
            self.parent_dialog.reapply_manual_layout()
            return
            
        # Update cursor based on hover position
        if self.selected_image is not None:
            img_data = self.parent_dialog.image_data[self.selected_image]
            img_rect = self.transform_rect_to_display(
                QRect(img_data["x"], img_data["y"], img_data["w"], img_data["h"])
            )
            
            handle = self.get_resize_handle(pos, img_rect)
            if handle:
                self.setCursor(self.get_handle_cursor(handle))
                return
            
            if img_rect.contains(pos):
                self.setCursor(Qt.SizeAllCursor)
                return
                
        # Reset cursor when not over handles or selected image
        self.setCursor(Qt.ArrowCursor)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.dragging = False
            self.resizing = False
            self.drag_start_pos = None
            self.image_start_pos = None
            self.resize_handle = None

    def transform_rect_to_display(self, rect):
        """Transform coordinates from layout image to display coordinates"""
        if not self.pixmap() or not self.parent_dialog:
            return rect
            
        # Get the scaled pixmap dimensions
        pixmap = self.pixmap()
        pixmap_width = pixmap.width()
        pixmap_height = pixmap.height()
        
        # Get the viewport dimensions
        viewport_width = self.width()
        viewport_height = self.height()
        
        # Calculate the offset if the image is centered
        x_offset = (viewport_width - pixmap_width) // 2 if viewport_width > pixmap_width else 0
        y_offset = (viewport_height - pixmap_height) // 2 if viewport_height > pixmap_height else 0
        
        # Calculate transformation ratios
        x_ratio = pixmap_width / self.parent_dialog.layout_image.shape[1]
        y_ratio = pixmap_height / self.parent_dialog.layout_image.shape[0]
        
        # Transform the rectangle with the offset
        return QRect(
            int(rect.x() * x_ratio) + x_offset,
            int(rect.y() * y_ratio) + y_offset,
            int(rect.width() * x_ratio),
            int(rect.height() * y_ratio)
        )

    def paintEvent(self, event):
        super().paintEvent(event)
        
        # Draw selection rectangle and handles if an image is selected
        if self.selected_image is not None and self.pixmap() and self.parent_dialog:
            painter = QPainter(self)
            
            # Get the selected image data
            img_data = self.parent_dialog.image_data[self.selected_image]
            
            # Transform to display coordinates
            img_rect = self.transform_rect_to_display(
                QRect(img_data["x"], img_data["y"], img_data["w"], img_data["h"])
            )
            
            # Draw selection rectangle
            pen = QPen(Qt.blue, 2, Qt.DashLine)
            painter.setPen(pen)
            painter.drawRect(img_rect)
            
            # Draw resize handles
            pen.setStyle(Qt.SolidLine)
            painter.setPen(pen)
            painter.setBrush(Qt.white)
            
            handle_size = self.handle_size
            
            # Corner handles
            painter.drawRect(img_rect.left() - handle_size//2, img_rect.top() - handle_size//2, handle_size, handle_size)
            painter.drawRect(img_rect.right() - handle_size//2, img_rect.top() - handle_size//2, handle_size, handle_size)
            painter.drawRect(img_rect.left() - handle_size//2, img_rect.bottom() - handle_size//2, handle_size, handle_size)
            painter.drawRect(img_rect.right() - handle_size//2, img_rect.bottom() - handle_size//2, handle_size, handle_size)
            
            # Edge handles
            painter.drawRect(img_rect.left() + img_rect.width()//2 - handle_size//2, img_rect.top() - handle_size//2, handle_size, handle_size)
            painter.drawRect(img_rect.left() + img_rect.width()//2 - handle_size//2, img_rect.bottom() - handle_size//2, handle_size, handle_size)
            painter.drawRect(img_rect.left() - handle_size//2, img_rect.top() + img_rect.height()//2 - handle_size//2, handle_size, handle_size)
            painter.drawRect(img_rect.right() - handle_size//2, img_rect.top() + img_rect.height()//2 - handle_size//2, handle_size, handle_size)
            
            painter.end()


# ====== Main Smart A4 Collage Dialog ======
class SmartA4CollageDialog(QDialog):
    def __init__(self, image_list):
        super().__init__()
        self.setWindowTitle("Smart A4 Collage Layout")
        self.resize(900, 600)
        self.image_list = image_list
        self.image_data = []  # store info for each image
        self.layout_image = None

        self.previewLabel = InteractiveLabel()
        self.previewLabel.set_parent_dialog(self)
        self.previewLabel.setAlignment(Qt.AlignCenter)
        self.previewLabel.setScaledContents(False)

        self.scrollArea = QScrollArea()
        self.scrollArea.setWidgetResizable(True)
        self.scrollArea.setWidget(self.previewLabel)

        self.exportPngBtn = QPushButton("Export as PNG")
        self.exportPngBtn.clicked.connect(self.export_as_png)

        self.exportPdfBtn = QPushButton("Export as PDF")
        self.exportPdfBtn.clicked.connect(self.export_as_pdf)

        self.printBtn = QPushButton("Print Layout")
        self.printBtn.clicked.connect(self.print_layout)

        self.layoutModeBox = QComboBox()
        self.layoutModeBox.addItems(["Default Collage", "Stack Vertically", "wallet (4)", "wallet (9)", "Grid 4x4", "Grid 5x5","Grid 6x6"])
        self.layoutModeBox.currentIndexChanged.connect(self.generate_collage)

        # Add Aspect Ratio Lock Button
        self.toggleRatioBtn = QPushButton("Toggle Aspect Ratio Lock")
        self.toggleRatioBtn.setCheckable(True)
        self.toggleRatioBtn.setChecked(True)
        
        # Reset Layout Button
        self.resetLayoutBtn = QPushButton("Reset Layout")
        self.resetLayoutBtn.clicked.connect(self.generate_collage)

        btnLayout = QHBoxLayout()
        btnLayout.addWidget(self.layoutModeBox)
        btnLayout.addWidget(self.resetLayoutBtn)
        btnLayout.addWidget(self.toggleRatioBtn)
        btnLayout.addWidget(self.exportPngBtn)
        btnLayout.addWidget(self.exportPdfBtn)
        btnLayout.addWidget(self.printBtn)

        mainLayout = QVBoxLayout()
        mainLayout.addWidget(self.scrollArea)
        mainLayout.addLayout(btnLayout)

        self.setLayout(mainLayout)
        self.generate_collage()

    def generate_collage(self):
        mode = self.layoutModeBox.currentText()
        a4_width_px = 2480
        a4_height_px = 3508
        padding = 40
        self.image_data = []
        canvas = np.ones((a4_height_px, a4_width_px, 3), dtype=np.uint8) * 255

        if mode == "Stack Vertically":
            y = padding
            for idx, img in enumerate(self.image_list):
                scale = (a4_width_px - 2*padding) / img.shape[1]
                new_w = int(img.shape[1] * scale)
                new_h = int(img.shape[0] * scale)
                resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)
                if y + new_h > a4_height_px:
                    break
                canvas[y:y+new_h, padding:padding+new_w] = resized
                self.image_data.append({"index": idx, "x": padding, "y": y, "w": new_w, "h": new_h, "image": img})
                y += new_h + padding

        elif mode == "wallet (4)":
            cell_w = (a4_width_px - 3*padding) // 2
            cell_h = (a4_height_px - 3*padding) // 2
            idx = 0
            for row in range(2):
                for col in range(2):
                    if idx >= len(self.image_list):
                        break
                    img = self.image_list[idx]
                    scale = min(cell_w / img.shape[1], cell_h / img.shape[0])
                    new_w, new_h = int(img.shape[1]*scale), int(img.shape[0]*scale)
                    resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)
                    x = padding + col*(cell_w + padding) + (cell_w - new_w)//2
                    y = padding + row*(cell_h + padding) + (cell_h - new_h)//2
                    canvas[y:y+new_h, x:x+new_w] = resized
                    self.image_data.append({"index": idx, "x": x, "y": y, "w": new_w, "h": new_h, "image": img})
                    idx += 1

        elif mode == "wallet (9)":
            cell_w = (a4_width_px - 4*padding) // 3
            cell_h = (a4_height_px - 4*padding) // 3
            idx = 0
            for row in range(3):
                for col in range(3):
                    if idx >= len(self.image_list):
                        break
                    img = self.image_list[idx]
                    scale = min(cell_w / img.shape[1], cell_h / img.shape[0])
                    new_w, new_h = int(img.shape[1]*scale), int(img.shape[0]*scale)
                    resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)
                    x = padding + col*(cell_w + padding) + (cell_w - new_w)//2
                    y = padding + row*(cell_h + padding) + (cell_h - new_h)//2
                    canvas[y:y+new_h, x:x+new_w] = resized
                    self.image_data.append({"index": idx, "x": x, "y": y, "w": new_w, "h": new_h, "image": img})
                    idx += 1


        elif mode == "Grid 4x4":
            cell_w = (a4_width_px - 5*padding) // 4
            cell_h = (a4_height_px - 5*padding) // 4
            idx = 0
            for row in range(4):
                for col in range(4):
                    if idx >= len(self.image_list):
                        break
                    img = self.image_list[idx]
                    scale = min(cell_w / img.shape[1], cell_h / img.shape[0])
                    new_w, new_h = int(img.shape[1]*scale), int(img.shape[0]*scale)
                    resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)
                    x = padding + col*(cell_w + padding) + (cell_w - new_w)//2
                    y = padding + row*(cell_h + padding) + (cell_h - new_h)//2
                    canvas[y:y+new_h, x:x+new_w] = resized
                    self.image_data.append({"index": idx, "x": x, "y": y, "w": new_w, "h": new_h, "image": img})
                    idx += 1
        elif mode == "Grid 5x5":
            cell_w = (a4_width_px - 6*padding) // 5
            cell_h = (a4_height_px - 6*padding) // 5
            idx = 0
            for row in range(5):
                for col in range(5):
                    if idx >= len(self.image_list):
                        break
                    img = self.image_list[idx]
                    scale = min(cell_w / img.shape[1], cell_h / img.shape[0])
                    new_w, new_h = int(img.shape[1]*scale), int(img.shape[0]*scale)
                    resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)
                    x = padding + col*(cell_w + padding) + (cell_w - new_w)//2
                    y = padding + row*(cell_h + padding) + (cell_h - new_h)//2
                    canvas[y:y+new_h, x:x+new_w] = resized
                    self.image_data.append({"index": idx, "x": x, "y": y, "w": new_w, "h": new_h, "image": img})
                    idx += 1



        elif mode == "Grid 6x6":
            cell_w = (a4_width_px - 7*padding) // 6
            cell_h = (a4_height_px - 7*padding) // 6
            idx = 0
            for row in range(6):
                for col in range(6):
                    if idx >= len(self.image_list):
                        break
                    img = self.image_list[idx]
                    scale = min(cell_w / img.shape[1], cell_h / img.shape[0])
                    new_w, new_h = int(img.shape[1]*scale), int(img.shape[0]*scale)
                    resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)
                    x = padding + col*(cell_w + padding) + (cell_w - new_w)//2
                    y = padding + row*(cell_h + padding) + (cell_h - new_h)//2
                    canvas[y:y+new_h, x:x+new_w] = resized
                    self.image_data.append({"index": idx, "x": x, "y": y, "w": new_w, "h": new_h, "image": img})
                    idx += 1

        else:  # Default Collage Mode
            sorted_images = sorted([(i, img) for i, img in enumerate(self.image_list)],
                                   key=lambda pair: pair[1].shape[0]*pair[1].shape[1], reverse=True)
            left_width = int(a4_width_px * 0.6)
            right_width = a4_width_px - left_width - 2 * padding
            if sorted_images:
                idx0, left_img = sorted_images[0]
                lh, lw = left_img.shape[:2]
                scale = min((a4_height_px - 2*padding) / lh, left_width / lw)
                new_lw, new_lh = int(lw * scale), int(lh * scale)
                resized_left = cv2.resize(left_img, (new_lw, new_lh), interpolation=cv2.INTER_AREA)
                canvas[padding:padding+new_lh, padding:padding+new_lw] = resized_left
                self.image_data.append({"index": idx0, "x": padding, "y": padding, "w": new_lw, "h": new_lh, "image": left_img})

                right_x = left_width + 2 * padding
                right_y = padding
                for idx, img in sorted_images[1:]:
                    ih, iw = img.shape[:2]
                    max_rh = (a4_height_px - 3 * padding) // 2
                    scale = min(max_rh / ih, right_width / iw)
                    nw, nh = int(iw * scale), int(ih * scale)
                    resized = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA)
                    if right_y + nh > a4_height_px:
                        break
                    canvas[right_y:right_y+nh, right_x:right_x+nw] = resized
                    self.image_data.append({"index": idx, "x": right_x, "y": right_y, "w": nw, "h": nh, "image": img})
                    right_y += nh + padding

        self.layout_image = canvas
        self.previewLabel.selected_image = None  # Reset selection
        self.update_preview()

    def update_preview(self):
        """Update the preview image"""
        if self.layout_image is None:
            return
            
        rgb = cv2.cvtColor(self.layout_image, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        qImg = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(qImg)
        self.previewLabel.setPixmap(pixmap.scaled(
            self.scrollArea.viewport().width(),
            self.scrollArea.viewport().height(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        ))
        self.previewLabel.update()  # Force repaint to show selection

    def reapply_manual_layout(self):
        """Redraw the layout with current image positions and selections"""
        if not self.image_data:
            return
            
        a4_width_px, a4_height_px = 2480, 3508
        canvas = np.ones((a4_height_px, a4_width_px, 3), dtype=np.uint8) * 255
        
        # Draw images in order (selected image will be drawn last to appear on top)
        selected_data = None
        
        for i, data in enumerate(self.image_data):
            if self.previewLabel.selected_image is not None and i == self.previewLabel.selected_image:
                selected_data = data
                continue
                
            x, y, w, h = data["x"], data["y"], data["w"], data["h"]
            img = cv2.resize(data["image"], (w, h), interpolation=cv2.INTER_AREA)
            # Make sure we stay within bounds
            canvas_h, canvas_w = canvas.shape[:2]
            x_end = min(x + w, canvas_w)
            y_end = min(y + h, canvas_h)
            w_adj = x_end - x
            h_adj = y_end - y
            
            if x >= 0 and y >= 0 and w_adj > 0 and h_adj > 0:
                canvas[y:y_end, x:x_end] = img[:h_adj, :w_adj]
        
        # Draw selected image last (on top)
        if selected_data is not None:
            x, y, w, h = selected_data["x"], selected_data["y"], selected_data["w"], selected_data["h"]
            img = cv2.resize(selected_data["image"], (w, h), interpolation=cv2.INTER_AREA)
            
            # Make sure we stay within bounds
            canvas_h, canvas_w = canvas.shape[:2]
            x_end = min(x + w, canvas_w)
            y_end = min(y + h, canvas_h)
            w_adj = x_end - x
            h_adj = y_end - y
            
            if x >= 0 and y >= 0 and w_adj > 0 and h_adj > 0:
                canvas[y:y_end, x:x_end] = img[:h_adj, :w_adj]
        
        self.layout_image = canvas
        self.update_preview()

    def export_as_png(self):
        if self.layout_image is not None:
            # Temporarily hide selection overlay for export
            temp_selection = self.previewLabel.selected_image
            self.previewLabel.selected_image = None
            self.reapply_manual_layout()
            
            filename, _ = QFileDialog.getSaveFileName(self, "Save PNG", "a4_collage_output.png", "PNG Files (*.png)")
            if filename:
                cv2.imwrite(filename, self.layout_image, [int(cv2.IMWRITE_PNG_COMPRESSION), 0])
                QMessageBox.information(self, "Export", f"Saved as {filename}")
            
            # Restore selection
            self.previewLabel.selected_image = temp_selection
            self.reapply_manual_layout()
            
    def export_as_pdf(self):
        if self.layout_image is not None:
            # Temporarily hide selection overlay for export
            temp_selection = self.previewLabel.selected_image
            self.previewLabel.selected_image = None
            self.reapply_manual_layout()
            
            pdf_path, _ = QFileDialog.getSaveFileName(self, "Save PDF", "a4_collage_output.pdf", "PDF Files (*.pdf)")
            if pdf_path:
                # Create a temporary PNG
                temp_img_path = os.path.join(os.path.dirname(pdf_path), "_temp_for_pdf.png")
                cv2.imwrite(temp_img_path, self.layout_image)
                
                # Create PDF
                h, w, _ = self.layout_image.shape
                pdf = FPDF(unit="pt", format=[w, h])
                pdf.add_page()
                pdf.image(temp_img_path, 0, 0)
                pdf.output(pdf_path)
                
                # Remove temporary image
                try:
                    os.remove(temp_img_path)
                except:
                    pass
                    
                QMessageBox.information(self, "Export", f"Saved as {pdf_path}")
            
            # Restore selection
            self.previewLabel.selected_image = temp_selection
            self.reapply_manual_layout()
            
    def print_layout(self):
        if self.layout_image is not None:
            # Temporarily hide selection overlay for printing
            temp_selection = self.previewLabel.selected_image
            self.previewLabel.selected_image = None
            self.reapply_manual_layout()
            
            temp_path = os.path.abspath("a4_collage_output.png")
            cv2.imwrite(temp_path, self.layout_image)
            try:
                os.startfile(temp_path, "print")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to print: {str(e)}")
                
            # Restore selection
            self.previewLabel.selected_image = temp_selection
            self.reapply_manual_layout()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    files, _ = QFileDialog.getOpenFileNames(None, "Select Images", "", "Image Files (*.png *.jpg *.jpeg *.bmp)")
    images = [cv2.imread(f) for f in files if os.path.exists(f)]
    images = [img for img in images if img is not None]

    if images:
        dlg = SmartA4CollageDialog(images)
        dlg.exec_()
    else:
        QMessageBox.critical(None, "No Images", "No valid images selected.")

    sys.exit(app.exec_())