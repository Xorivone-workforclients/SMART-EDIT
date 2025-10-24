import sys
import os
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QGraphicsView, QGraphicsScene, QFileDialog, QAction, QMenu,
                             QPushButton, QInputDialog, QColorDialog, QSpinBox, QLabel,
                             QMessageBox, QToolBar, QGraphicsPixmapItem, QActionGroup,
                             QInputDialog, QGridLayout, QDialog, QComboBox, QSizePolicy)
from PyQt5.QtGui import QImage, QPixmap, QPainter, QPen, QColor, QTransform, QCursor
from PyQt5.QtCore import Qt, QPoint, QRectF, QSize
import cv2
import numpy as np
from PIL import Image as PILImage  # For JPEG saving with quality

class ImageViewer(QGraphicsView):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.scene = QGraphicsScene()
        self.setScene(self.scene)
        self.image_item = None
        self.image = None
        self.zoom_factor = 1.0
        self.rotation_angle = 0
        self.flipped_horizontally = False
        self.flipped_vertically = False
        self.fit_to_window = False
        self.last_pan_point = QPoint()
        self.drawing = False
        self.drawing_path = []
        self.drawing_color = QColor(0, 0, 0)
        self.drawing_pen_width = 2
        self.erasing = False
        self.erase_radius = 10
        self.crop_start_point = None
        self.crop_rect_item = None
        self.lasso_points = []
        self.magnetic_lasso_active = False # Placeholder
        self.pen_points = []
        self.current_mask = None

        self.setRenderHint(QPainter.Antialiasing)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorUnderMouse)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

    def loadImage(self, path):
        self.image = cv2.imread(path)
        if self.image is not None:
            self.image = cv2.cvtColor(self.image, cv2.COLOR_BGR2RGB)
            self.updatePixmap()
            return True
        return False

    def saveImage(self, path, quality=95):
        if self.image is not None:
            img_pil = PILImage.fromarray(self.image)
            try:
                if path.lower().endswith(('.jpg', '.jpeg')):
                    img_pil.save(path, quality=quality)
                else:
                    img_pil.save(path)
                return True
            except Exception as e:
                QMessageBox.critical(self, "Error Saving", f"Could not save image: {e}")
                return False
        return False

    def updatePixmap(self):
        if self.image is not None:
            h, w, ch = self.image.shape
            bytes_per_line = ch * w
            q_image = QImage(self.image.data, w, h, bytes_per_line, QImage.Format_RGB888)
            pixmap = QPixmap.fromImage(q_image)

            transform = QTransform()
            transform.scale(self.zoom_factor, self.zoom_factor)
            transform.rotate(self.rotation_angle)
            if self.flipped_horizontally:
                transform.scale(-1, 1)
            if self.flipped_vertically:
                transform.scale(1, -1)

            self.scene.clear()
            self.image_item = self.scene.addPixmap(pixmap.transformed(transform))
            if self.fit_to_window:
                self.fitInView(self.scene.itemsBoundingRect(), Qt.KeepAspectRatio)
            else:
                self.setSceneRect(self.scene.itemsBoundingRect())

    def zoomIn(self):
        self.zoom_factor *= 1.25
        self.updatePixmap()

    def zoomOut(self):
        self.zoom_factor /= 1.25
        self.updatePixmap()

    def rotateLeft(self):
        self.rotation_angle -= 90
        self.updatePixmap()

    def rotateRight(self):
        self.rotation_angle += 90
        self.updatePixmap()

    def flipHorizontal(self):
        self.flipped_horizontally = not self.flipped_horizontally
        self.updatePixmap()

    def flipVertical(self):
        self.flipped_vertically = not self.flipped_vertically
        self.updatePixmap()

    def toggleFitToWindow(self, checked):
        self.fit_to_window = checked
        if self.image_item:
            if checked:
                self.fitInView(self.scene.itemsBoundingRect(), Qt.KeepAspectRatio)
            else:
                self.setSceneRect(self.scene.itemsBoundingRect())

    def startDrawing(self, pos):
        self.drawing = True
        self.drawing_path = [pos]

    def drawPoint(self, pos):
        if self.drawing and self.image is not None:
            self.drawing_path.append(pos)
            self.updateDrawing()

    def endDrawing(self):
        if self.drawing and self.image is not None and len(self.drawing_path) > 1:
            painter = QPainter(self.image_item.pixmap())
            pen = QPen(self.drawing_color, self.drawing_pen_width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            painter.setPen(pen)
            path = QPainterPath(self.drawing_path[0])
            for point in self.drawing_path[1:]:
                path.lineTo(point)
            painter.drawPath(path)
            painter.end()
            self.updatePixmap()
        self.drawing = False
        self.drawing_path = []

    def startErasing(self, pos):
        self.erasing = True
        self.erase(pos)

    def erase(self, pos):
        if self.erasing and self.image is not None:
            radius = self.erase_radius
            center = self.mapToScene(pos).toPoint()
            x, y = int(center.x()), int(center.y())
            if 0 <= y < self.image.shape[0] and 0 <= x < self.image.shape[1]:
                painter = QPainter(self.image_item.pixmap())
                painter.setCompositionMode(QPainter.CompositionMode_Clear)
                eraser_pen = QPen(Qt.transparent, 2 * radius, Qt.SolidLine, Qt.RoundCap)
                painter.setPen(eraser_pen)
                painter.drawPoint(center)
                painter.end()
                self.updatePixmap()

    def endErasing(self):
        self.erasing = False

    def startCrop(self, pos):
        self.crop_start_point = self.mapToScene(pos).toPoint()
        if self.crop_rect_item:
            self.scene.removeItem(self.crop_rect_item)
            self.crop_rect_item = None

    def updateCrop(self, pos):
        if self.crop_start_point:
            end_point = self.mapToScene(pos).toPoint()
            rect = QRectF(self.crop_start_point, end_point).normalized()
            if not self.crop_rect_item:
                pen = QPen(QColor(0, 255, 0), 1, Qt.DashLine)
                self.crop_rect_item = self.scene.addRect(rect, pen)
            else:
                self.crop_rect_item.setRect(rect)

    def endCrop(self):
        if self.crop_rect_item and self.image is not None:
            crop_rect_scene = self.crop_rect_item.rect()
            crop_rect_view = self.mapFromScene(crop_rect_scene).boundingRect()
            x1, y1 = int(crop_rect_view.x()), int(crop_rect_view.y())
            x2, y2 = int(crop_rect_view.x() + crop_rect_view.width()), int(crop_rect_view.y() + crop_rect_view.height())

            x1 = max(0, min(x1, self.image.shape[1]))
            y1 = max(0, min(y1, self.image.shape[0]))
            x2 = max(0, min(x2, self.image.shape[1]))
            y2 = max(0, min(y2, self.image.shape[0]))

            if x1 < x2 and y1 < y2:
                self.image = self.image[y1:y2, x1:x2]
                self.updatePixmap()

            self.scene.removeItem(self.crop_rect_item)
            self.crop_rect_item = None
            self.crop_start_point = None

    def startLasso(self, pos):
        self.lasso_points = [self.mapToScene(pos).toPoint()]

    def addLassoPoint(self, pos):
        if self.lasso_points:
            self.lasso_points.append(self.mapToScene(pos).toPoint())
            self.updateLassoDrawing()

    def endLasso(self):
        if len(self.lasso_points) > 2 and self.image is not None:
            path = QPainterPath(self.lasso_points[0])
            for point in self.lasso_points[1:]:
                path.lineTo(point)
            path.closeSubpath()

            mask = np.zeros((self.image.shape[0], self.image.shape[1]), dtype=np.uint8)
            polygon = np.array([[p.x(), p.y()] for p in self.lasso_points], dtype=np.int32)
            cv2.fillPoly(mask, [polygon], 255)

            self.current_mask = mask
            self.applyMaskToSelection()
        self.lasso_points = []
        self.updatePixmap() # To remove any drawing artifacts

    def updateLassoDrawing(self):
        if self.lasso_points and self.image_item:
            painter = QPainter(self.image_item.pixmap())
            pen = QPen(QColor(255, 0, 0), 1, Qt.SolidLine)
            painter.setPen(pen)
            path = QPainterPath(self.lasso_points[0])
            for point in self.lasso_points[1:]:
                path.lineTo(point)
            painter.drawPath(path)
            painter.end()
            self.updatePixmap() # Redraw to show the lasso in progress

    def startPenTool(self, pos):
        self.pen_points = [self.mapToScene(pos).toPoint()]

    def addPenPoint(self, pos):
        if self.pen_points:
            self.pen_points.append(self.mapToScene(pos).toPoint())
            self.updatePenDrawing()

    def endPenTool(self):
        if len(self.pen_points) > 2 and self.image is not None:
            path = QPainterPath(self.pen_points[0])
            for point in self.pen_points[1:]:
                path.lineTo(point)
            path.closeSubpath()

            mask = np.zeros((self.image.shape[0], self.image.shape[1]), dtype=np.uint8)
            polygon = np.array([[p.x(), p.y()] for p in self.pen_points], dtype=np.int32)
            cv2.fillPoly(mask, [polygon], 255)

            self.current_mask = mask
            self.applyMaskToSelection()
        self.pen_points = []
        self.updatePixmap() # To remove any drawing artifacts

    def updatePenDrawing(self):
        if self.pen_points and self.image_item:
            painter = QPainter(self.image_item.pixmap())
            pen = QPen(QColor(0, 0, 255), 1, Qt.SolidLine)
            painter.setPen(pen)
            path = QPainterPath(self.pen_points[0])
            for point in self.pen_points[1:]:
                path.lineTo(point)
            painter.drawPath(path)
            painter.end()
            self.updatePixmap() # Redraw to show the pen tool path in progress

    def applyMaskToSelection(self):
        if self.image is not None and self.current_mask is not None:
            masked_image = cv2.bitwise_and(self.image, self.image, mask=self.current_mask)
            h, w = self.current_mask.shape
            alpha_channel = self.current_mask
            masked_rgba = cv2.cvtColor(masked_image, cv2.COLOR_RGB2RGBA)
            masked_rgba[:, :, 3] = alpha_channel
            h, w, ch = masked_rgba.shape
            bytes_per_line = ch * w
            q_image = QImage(masked_rgba.data, w, h, bytes_per_line, QImage.Format_RGBA8888)
            pixmap = QPixmap.fromImage(q_image)

            transform = QTransform()
            transform.scale(self.zoom_factor, self.zoom_factor)
            transform.rotate(self.rotation_angle)
            if self.flipped_horizontally:
                transform.scale(-1, 1)
            if self.flipped_vertically:
                transform.scale(1, -1)

            self.scene.clear()
            self.image_item = self.scene.addPixmap(pixmap.transformed(transform))
            self.setSceneRect(self.scene.itemsBoundingRect())
            self.current_mask = None # Reset mask after application

    def mousePressEvent(self, event):
        if self.image_item:
            if event.button() == Qt.LeftButton:
                if self.drawing:
                    self.startDrawing(event.pos())
                elif self.erasing:
                    self.startErasing(event.pos())
                elif self.crop_start_point is None:
                    if self.lasso_points:
                        self.startLasso(event.pos())
                    elif self.pen_points:
                        self.startPenTool(event.pos())
                    else:
                        self.last_pan_point = event.pos()
            elif event.button() == Qt.MiddleButton:
                self.setDragMode(QGraphicsView.ScrollHandDrag)
                self.middleMouseButtonPressEvent(event)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.image_item:
            if event.buttons() == Qt.LeftButton:
                if self.drawing:
                    self.drawPoint(event.pos())
                elif self.erasing:
                    self.erase(event.pos())
                elif self.crop_start_point:
                    self.updateCrop(event.pos())
                elif self.lasso_points:
                    self.addLassoPoint(event.pos())
                elif self.pen_points:
                    self.addPenPoint(event.pos())
                else:
                    current_pos = event.pos()
                    delta = current_pos - self.last_pan_point
                    self.translate(delta.x(), delta.y())
                    self.last_pan_point = current_pos
            elif event.buttons() == Qt.MiddleButton and self.dragMode() == QGraphicsView.ScrollHandDrag:
                self.middleMouseButtonMoveEvent(event)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.image_item:
            if event.button() == Qt.LeftButton:
                if self.drawing:
                    self.endDrawing()
                elif self.erasing:
                    self.endErasing()
                elif self.crop_start_point:
                    self.endCrop()
                elif self.lasso_points:
                    self.endLasso()
                elif self.pen_points:
                    self.endPenTool()
            elif event.button() == Qt.MiddleButton:
                self.setDragMode(QGraphicsView.NoDrag)
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event):
        if self.image_item and not self.fit_to_window:
            zoom_in_factor = 1.25
            zoom_out_factor =