import cv2
import numpy as np
import tkinter as tk
from tkinter import filedialog, Button
from PIL import Image, ImageTk

class DocumentDeskewer:
    def __init__(self, root):
        self.root = root
        self.root.title("Document Deskew Tool")
        
        # Variables to store images
        self.original_image = None
        self.current_image = None
        self.processed_image = None
        
        # Create GUI elements
        self.setup_ui()
    
    def setup_ui(self):
        # Main frame
        self.main_frame = tk.Frame(self.root)
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Image display area
        self.image_label = tk.Label(self.main_frame)
        self.image_label.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Button frame
        self.button_frame = tk.Frame(self.main_frame)
        self.button_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # Load Image button
        self.load_button = Button(self.button_frame, text="Load Image", command=self.load_image)
        self.load_button.pack(side=tk.LEFT, padx=5)
        
        # Deskew button (initially disabled)
        self.deskew_button = Button(self.button_frame, text="Straighten Document", 
                                   command=self.deskew_document, state=tk.DISABLED)
        self.deskew_button.pack(side=tk.LEFT, padx=5)
        
        # Save button (initially disabled)
        self.save_button = Button(self.button_frame, text="Save Image", 
                                 command=self.save_image, state=tk.DISABLED)
        self.save_button.pack(side=tk.LEFT, padx=5)
        
        # Reset button (initially disabled)
        self.reset_button = Button(self.button_frame, text="Reset", 
                                  command=self.reset_image, state=tk.DISABLED)
        self.reset_button.pack(side=tk.LEFT, padx=5)
        
    def load_image(self):
        # Open file dialog to select an image
        file_path = filedialog.askopenfilename(
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.bmp")]
        )
        
        if file_path:
            # Load the image using OpenCV
            self.original_image = cv2.imread(file_path)
            self.current_image = self.original_image.copy()
            
            # Enable buttons
            self.deskew_button.config(state=tk.NORMAL)
            self.reset_button.config(state=tk.NORMAL)
            
            # Display the image
            self.display_image(self.current_image)
    
    def display_image(self, image):
        # Convert the OpenCV image to a format Tkinter can display
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        image_pil = Image.fromarray(image_rgb)
        
        # Resize if needed to fit display
        max_height = 600
        max_width = 800
        img_width, img_height = image_pil.size
        
        scale_factor = min(max_width/img_width, max_height/img_height)
        if scale_factor < 1:
            new_width = int(img_width * scale_factor)
            new_height = int(img_height * scale_factor)
            image_pil = image_pil.resize((new_width, new_height), Image.LANCZOS)
            
        # Convert to PhotoImage for display
        self.tk_image = ImageTk.PhotoImage(image_pil)
        self.image_label.config(image=self.tk_image)
        
    def deskew_document(self):
        if self.current_image is None:
            return
            
        # Convert to grayscale
        gray = cv2.cvtColor(self.current_image, cv2.COLOR_BGR2GRAY)
        
        # Apply Gaussian blur to reduce noise
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        
        # Apply adaptive thresholding to create a binary image
        binary = cv2.adaptiveThreshold(
            blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 11, 2
        )
        
        # Find edges using Canny
        edges = cv2.Canny(binary, 50, 150, apertureSize=3)
        
        # Detect lines using Hough transform
        lines = cv2.HoughLinesP(
            edges, 1, np.pi/180, threshold=100, minLineLength=100, maxLineGap=10
        )
        
        if lines is not None and len(lines) > 0:
            # Calculate the angles of the lines
            angles = []
            for line in lines:
                x1, y1, x2, y2 = line[0]
                # Skip vertical lines as they can skew the calculation
                if x2 - x1 == 0:
                    continue
                angle = np.arctan2(y2 - y1, x2 - x1) * 180 / np.pi
                
                # Only consider angles close to horizontal or vertical
                # (documents are usually rectangular with clear edges)
                angle_mod_90 = abs(angle) % 90
                if angle_mod_90 < 45:
                    angle_to_horizontal = angle_mod_90
                else:
                    angle_to_horizontal = 90 - angle_mod_90
                    
                if angle_to_horizontal < 20:  # Filter out outliers
                    angles.append(angle)
            
            if angles:
                # Get the median angle to avoid outliers
                skew_angle = np.median(angles)
                
                # If the angle is close to 90 degrees, adjust it to represent the skew properly
                if abs(abs(skew_angle) - 90) < 10:
                    if skew_angle > 0:
                        skew_angle = skew_angle - 90
                    else:
                        skew_angle = skew_angle + 90
                        
                # Get image dimensions
                h, w = self.current_image.shape[:2]
                center = (w // 2, h // 2)
                
                # Create rotation matrix and rotate the image
                M = cv2.getRotationMatrix2D(center, skew_angle, 1.0)
                rotated = cv2.warpAffine(
                    self.current_image, M, (w, h), 
                    flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE
                )
                
                # Update the current image
                self.processed_image = rotated
                self.current_image = rotated
                self.display_image(self.current_image)
                
                # Enable save button
                self.save_button.config(state=tk.NORMAL)
                
                return
                
        # If no valid lines were found
        print("Could not determine skew angle - no clear document edges detected")
    
    def save_image(self):
        if self.current_image is None:
            return
            
        file_path = filedialog.asksaveasfilename(
            defaultextension=".jpg",
            filetypes=[("JPEG files", "*.jpg"), ("PNG files", "*.png"), ("All files", "*.*")]
        )
        
        if file_path:
            cv2.imwrite(file_path, self.current_image)
    
    def reset_image(self):
        if self.original_image is not None:
            self.current_image = self.original_image.copy()
            self.processed_image = None
            self.display_image(self.current_image)
            
            # Disable save button if no processing has been done
            self.save_button.config(state=tk.DISABLED)

# Function to run the application standalone
def run_deskewer():
    root = tk.Tk()
    app = DocumentDeskewer(root)
    root.mainloop()

# Function to create the deskew button for integration into existing app
def create_deskew_button(parent_frame, image_processor):
    """
    Creates a deskew button that can be integrated into an existing application
    
    Parameters:
        parent_frame: The tkinter frame to add this button to
        image_processor: A function that takes an image and returns the processed image
                        after the deskew button is clicked
    
    Returns:
        The created button
    """
    deskew_button = Button(
        parent_frame, 
        text="Straighten Document",
        command=lambda: image_processor(deskew_document_function)
    )
    return deskew_button

def deskew_document_function(image):
    """
    Function that performs document deskewing
    
    Parameters:
        image: The OpenCV image to process
        
    Returns:
        The deskewed image
    """
    if image is None:
        return None
            
    # Convert to grayscale
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    # Apply Gaussian blur to reduce noise
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    
    # Apply adaptive thresholding to create a binary image
    binary = cv2.adaptiveThreshold(
        blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 11, 2
    )
    
    # Find edges using Canny
    edges = cv2.Canny(binary, 50, 150, apertureSize=3)
    
    # Detect lines using Hough transform
    lines = cv2.HoughLinesP(
        edges, 1, np.pi/180, threshold=100, minLineLength=100, maxLineGap=10
    )
    
    if lines is not None and len(lines) > 0:
        # Calculate the angles of the lines
        angles = []
        for line in lines:
            x1, y1, x2, y2 = line[0]
            # Skip vertical lines as they can skew the calculation
            if x2 - x1 == 0:
                continue
            angle = np.arctan2(y2 - y1, x2 - x1) * 180 / np.pi
            
            # Only consider angles close to horizontal or vertical
            angle_mod_90 = abs(angle) % 90
            if angle_mod_90 < 45:
                angle_to_horizontal = angle_mod_90
            else:
                angle_to_horizontal = 90 - angle_mod_90
                
            if angle_to_horizontal < 20:  # Filter out outliers
                angles.append(angle)
        
        if angles:
            # Get the median angle to avoid outliers
            skew_angle = np.median(angles)
            
            # If the angle is close to 90 degrees, adjust it
            if abs(abs(skew_angle) - 90) < 10:
                if skew_angle > 0:
                    skew_angle = skew_angle - 90
                else:
                    skew_angle = skew_angle + 90
                    
            # Get image dimensions
            h, w = image.shape[:2]
            center = (w // 2, h // 2)
            
            # Create rotation matrix and rotate the image
            M = cv2.getRotationMatrix2D(center, skew_angle, 1.0)
            rotated = cv2.warpAffine(
                image, M, (w, h), 
                flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE
            )
            
            return rotated
                
    # If no valid lines were found, return the original image
    print("Could not determine skew angle - no clear document edges detected")
    return image

# Example of how to use this in your main application
if __name__ == "__main__":
    run_deskewer()