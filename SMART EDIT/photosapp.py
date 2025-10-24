import sys
import cv2
import numpy as np
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QLabel, QFileDialog, QAction, QToolBar, QGraphicsScene,
    QGraphicsView, QGraphicsPixmapItem, QInputDialog, QMessageBox
)
from PyQt5.QtGui import QPixmap, QImage, QIcon
from PyQt5.QtCore import Qt


class PhotoEditor(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Smart Photo Editor")
        self.setGeometry(100, 100, 1200, 800)

        # State
        self.image = None              # OpenCV image
        self.original = None           # For undo
        self.filename = None
        self.zoom_scale = 1.0

        # UI Components
        self.init_ui()

    def init_ui(self):
        self.create_menu()
        self.create_toolbar()
        self.create_viewer()
        self.statusBar().showMessage("Ready")

    def create_menu(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("File")

        open_action = QAction("Open", self)
        open_action.triggered.connect(self.open_image)
        file_menu.addAction(open_action)

        save_action = QAction("Save", self)
        save_action.triggered.connect(self.save_image)
        file_menu.addAction(save_action)

        saveas_action = QAction("Save As", self)
        saveas_action.triggered.connect(self.save_image_as)
        file_menu.addAction(saveas_action)

        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

    def create_toolbar(self):
        toolbar = QToolBar("Main Toolbar")
        self.addToolBar(toolbar)

        toolbar.addAction(self.create_icon_action("📂", "Open Image", self.open_image))
        toolbar.addAction(self.create_icon_action("💾", "Save", self.save_image))
        toolbar.addSeparator()
        toolbar.addAction(self.create_icon_action("🔄", "Rotate Left", self.rotate_left))
        toolbar.addAction(self.create_icon_action("🔁", "Rotate Right", self.rotate_right))
        toolbar.addAction(self.create_icon_action("🔃", "Flip Horizontal", self.flip_horizontal))
        toolbar.addSeparator()
        toolbar.addAction(self.create_icon_action("➕", "Zoom In", self.zoom_in))
        toolbar.addAction(self.create_icon_action("➖", "Zoom Out", self.zoom_out))
        toolbar.addSeparator()
        toolbar.addAction(self.create_icon_action("✂️", "Crop", self.crop_image))
        toolbar.addAction(self.create_icon_action("📐", "Resize", self.resize_image))

    def create_icon_action(self, emoji, tooltip, handler):
        action = QAction(emoji, self)
        action.setToolTip(tooltip)
        action.triggered.connect(handler)
        return action

    def create_viewer(self):
        self.scene = QGraphicsScene()
        self.view = QGraphicsView(self.scene)
        self.setCentralWidget(self.view)

    def show_image(self):
        if self.image is None:
            return
        rgb_image = cv2.cvtColor(self.image, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_image.shape
        bytes_per_line = ch * w
        q_image = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(q_image)
        self.scene.clear()
        self.pixmap_item = QGraphicsPixmapItem(pixmap)
        self.scene.addItem(self.pixmap_item)
        self.view.setScene(self.scene)
        self.statusBar().showMessage(f"{w}x{h} | Zoom: {int(self.zoom_scale * 100)}%")

    def open_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open Image", "", "Images (*.png *.jpg *.bmp)")
        if path:
            self.image = cv2.imread(path)
            self.original = self.image.copy()
            self.filename = path
            self.zoom_scale = 1.0
            self.show_image()

    def save_image(self):
        if self.image is not None and self.filename:
            cv2.imwrite(self.filename, self.image)
            self.statusBar().showMessage("Saved successfully!")

    def save_image_as(self):
        if self.image is not None:
            path, _ = QFileDialog.getSaveFileName(self, "Save As", "", "Images (*.png *.jpg *.bmp)")
            if path:
                cv2.imwrite(path, self.image)
                self.filename = path
                self.statusBar().showMessage("Saved to new file!")

    def rotate_left(self):
        if self.image is not None:
            self.image = cv2.rotate(self.image, cv2.ROTATE_90_COUNTERCLOCKWISE)
            self.show_image()

    def rotate_right(self):
        if self.image is not None:
            self.image = cv2.rotate(self.image, cv2.ROTATE_90_CLOCKWISE)
            self.show_image()

    def flip_horizontal(self):
        if self.image is not None:
            self.image = cv2.flip(self.image, 1)
            self.show_image()

    def zoom_in(self):
        self.zoom_scale *= 1.25
        self.view.scale(1.25, 1.25)

    def zoom_out(self):
        self.zoom_scale *= 0.8
        self.view.scale(0.8, 0.8)

    def crop_image(self):
        if self.image is None:
            return
        h, w = self.image.shape[:2]
        x, ok = QInputDialog.getInt(self, "Crop X", "Start X:", 0, 0, w)
        y, ok2 = QInputDialog.getInt(self, "Crop Y", "Start Y:", 0, 0, h)
        width, ok3 = QInputDialog.getInt(self, "Crop Width", "Width:", w//2, 1, w)
        height, ok4 = QInputDialog.getInt(self, "Crop Height", "Height:", h//2, 1, h)
        if ok and ok2 and ok3 and ok4:
            self.image = self.image[y:y+height, x:x+width]
            self.show_image()

    def resize_image(self):
        if self.image is None:
            return
        w, ok1 = QInputDialog.getInt(self, "Resize Width", "Width:", self.image.shape[1])
        h, ok2 = QInputDialog.getInt(self, "Resize Height", "Height:", self.image.shape[0])
        if ok1 and ok2:
            self.image = cv2.resize(self.image, (w, h), interpolation=cv2.INTER_AREA)
            self.show_image()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    editor = PhotoEditor()
    editor.show()
    sys.exit(app.exec_())
