import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
import os

class PhotoCropperApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Photo Cropper")
        self.root.geometry("900x700")
        
        # Variables
        self.image_path = None
        self.original_image = None
        self.display_image = None
        self.cropping = False
        self.crop_start_x = None
        self.crop_start_y = None
        self.crop_rect = None
        self.current_scale = 1.0
        self.original_width = 0
        self.original_height = 0
        
        # Menu bar
        self.menu_bar = tk.Menu(root)
        self.root.config(menu=self.menu_bar)
        
        # File menu
        self.file_menu = tk.Menu(self.menu_bar, tearoff=0)
        self.menu_bar.add_cascade(label="File", menu=self.file_menu)
        self.file_menu.add_command(label="Open", command=self.open_image)
        self.file_menu.add_command(label="Save Cropped", command=self.save_cropped_image, state="disabled")
        self.file_menu.add_separator()
        self.file_menu.add_command(label="Exit", command=root.quit)
        
        # Main frame
        self.main_frame = tk.Frame(root)
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Canvas for image display
        self.canvas_frame = tk.Frame(self.main_frame)
        self.canvas_frame.pack(fill=tk.BOTH, expand=True)
        
        self.canvas = tk.Canvas(self.canvas_frame, bg="gray90", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        # Scrollbars
        self.h_scrollbar = tk.Scrollbar(self.canvas_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        self.h_scrollbar.pack(fill=tk.X, side=tk.BOTTOM)
        
        self.v_scrollbar = tk.Scrollbar(self.canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        self.v_scrollbar.pack(fill=tk.Y, side=tk.RIGHT)
        
        self.canvas.configure(xscrollcommand=self.h_scrollbar.set, yscrollcommand=self.v_scrollbar.set)
        
        # Controls frame
        self.controls_frame = tk.Frame(self.main_frame)
        self.controls_frame.pack(fill=tk.X, pady=10)
        
        # Zoom controls
        self.zoom_label = tk.Label(self.controls_frame, text="Zoom:")
        self.zoom_label.pack(side=tk.LEFT, padx=5)
        
        self.zoom_out_btn = tk.Button(self.controls_frame, text="-", width=3, command=self.zoom_out)
        self.zoom_out_btn.pack(side=tk.LEFT, padx=2)
        
        self.zoom_reset_btn = tk.Button(self.controls_frame, text="100%", width=5, command=self.zoom_reset)
        self.zoom_reset_btn.pack(side=tk.LEFT, padx=2)
        
        self.zoom_in_btn = tk.Button(self.controls_frame, text="+", width=3, command=self.zoom_in)
        self.zoom_in_btn.pack(side=tk.LEFT, padx=2)
        
        # Status frame
        self.status_frame = tk.Frame(self.main_frame)
        self.status_frame.pack(fill=tk.X, pady=5)
        
        self.status_label = tk.Label(self.status_frame, text="No image loaded", anchor="w")
        self.status_label.pack(side=tk.LEFT, padx=5)
        
        self.crop_info_label = tk.Label(self.status_frame, text="", anchor="e")
        self.crop_info_label.pack(side=tk.RIGHT, padx=5)
        
        # Button frame
        self.button_frame = tk.Frame(self.main_frame)
        self.button_frame.pack(fill=tk.X, pady=5)
        
        self.load_btn = tk.Button(self.button_frame, text="Load Image", command=self.open_image)
        self.load_btn.pack(side=tk.LEFT, padx=5)
        
        self.crop_btn = tk.Button(self.button_frame, text="Crop Image", command=self.save_cropped_image, state=tk.DISABLED)
        self.crop_btn.pack(side=tk.LEFT, padx=5)
        
        self.reset_crop_btn = tk.Button(self.button_frame, text="Reset Crop", command=self.reset_crop, state=tk.DISABLED)
        self.reset_crop_btn.pack(side=tk.LEFT, padx=5)
        
        # Bind events
        self.canvas.bind("<ButtonPress-1>", self.on_mouse_down)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_up)
        self.canvas.bind("<Configure>", self.on_canvas_resize)
        self.root.bind("<Control-o>", lambda event: self.open_image())
        self.root.bind("<Control-s>", lambda event: self.save_cropped_image())
        self.root.bind("<MouseWheel>", self.on_mouse_wheel)  # Windows
        self.root.bind("<Button-4>", self.on_mouse_wheel)  # Linux scroll up
        self.root.bind("<Button-5>", self.on_mouse_wheel)  # Linux scroll down
        
    def open_image(self):
        """Open an image file"""
        file_path = filedialog.askopenfilename(
            title="Select Image",
            filetypes=[
                ("Image Files", "*.jpg *.jpeg *.png *.bmp *.gif"),
                ("All Files", "*.*")
            ]
        )
        
        if file_path:
            try:
                self.image_path = file_path
                self.original_image = Image.open(file_path)
                self.original_width, self.original_height = self.original_image.size
                
                # Reset cropping state
                self.reset_crop()
                
                # Update display
                self.update_display()
                
                # Enable crop button
                self.crop_btn.config(state=tk.NORMAL)
                self.file_menu.entryconfig("Save Cropped", state="normal")
                
                # Update status
                self.status_label.config(text=f"Loaded: {os.path.basename(file_path)}")
                
                # Update canvas scrollregion
                self.canvas.config(scrollregion=self.canvas.bbox(tk.ALL))
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to open image: {str(e)}")
    
    def update_display(self):
        """Update the image display on canvas"""
        if self.original_image:
            # Clear canvas
            self.canvas.delete("all")
            
            # Calculate new dimensions
            new_width = int(self.original_width * self.current_scale)
            new_height = int(self.original_height * self.current_scale)
            
            # Resize image for display
            resized_image = self.original_image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            self.display_image = ImageTk.PhotoImage(resized_image)
            
            # Display image on canvas
            self.canvas.create_image(0, 0, anchor=tk.NW, image=self.display_image)
            
            # Update canvas scrollregion
            self.canvas.config(scrollregion=self.canvas.bbox(tk.ALL))
            
            # Redraw crop rectangle if needed
            if self.crop_rect:
                self.redraw_crop_rect()
    
    def on_mouse_down(self, event):
        """Handle mouse press event to start crop selection"""
        if not self.original_image:
            return
            
        # Get canvas coordinates
        canvas_x = self.canvas.canvasx(event.x)
        canvas_y = self.canvas.canvasy(event.y)
        
        # Check if within image bounds
        if 0 <= canvas_x <= self.original_width * self.current_scale and \
           0 <= canvas_y <= self.original_height * self.current_scale:
            # Start cropping
            self.cropping = True
            self.crop_start_x = canvas_x
            self.crop_start_y = canvas_y
            
            # Remove previous crop rectangle if it exists
            if self.crop_rect:
                self.canvas.delete(self.crop_rect)
                self.crop_rect = None
            
            # Create new crop rectangle
            self.crop_rect = self.canvas.create_rectangle(
                canvas_x, canvas_y, canvas_x, canvas_y,
                outline="red", width=2, dash=(4, 4)
            )
    
    def on_mouse_drag(self, event):
        """Handle mouse drag event to update crop selection"""
        if not self.cropping or not self.crop_rect:
            return
            
        # Get canvas coordinates
        canvas_x = self.canvas.canvasx(event.x)
        canvas_y = self.canvas.canvasy(event.y)
        
        # Ensure coordinates are within image bounds
        canvas_x = max(0, min(canvas_x, self.original_width * self.current_scale))
        canvas_y = max(0, min(canvas_y, self.original_height * self.current_scale))
        
        # Update crop rectangle
        self.canvas.coords(self.crop_rect, self.crop_start_x, self.crop_start_y, canvas_x, canvas_y)
        
        # Update crop info
        crop_width = abs(canvas_x - self.crop_start_x) / self.current_scale
        crop_height = abs(canvas_y - self.crop_start_y) / self.current_scale
        self.crop_info_label.config(text=f"Selection: {int(crop_width)}×{int(crop_height)} px")
    
    def on_mouse_up(self, event):
        """Handle mouse release event to finalize crop selection"""
        if not self.cropping:
            return
            
        self.cropping = False
        
        # Enable reset crop button
        if self.crop_rect:
            self.reset_crop_btn.config(state=tk.NORMAL)
    
    def redraw_crop_rect(self):
        """Redraw crop rectangle after zoom/resize"""
        if not self.crop_rect:
            return
            
        # Get current coordinates
        x1, y1, x2, y2 = self.canvas.coords(self.crop_rect)
        
        # Delete and recreate rectangle
        self.canvas.delete(self.crop_rect)
        self.crop_rect = self.canvas.create_rectangle(x1, y1, x2, y2, outline="red", width=2, dash=(4, 4))
    
    def reset_crop(self):
        """Reset crop selection"""
        if self.crop_rect:
            self.canvas.delete(self.crop_rect)
            self.crop_rect = None
            self.crop_info_label.config(text="")
            self.reset_crop_btn.config(state=tk.DISABLED)
    
    def save_cropped_image(self):
        """Save the cropped portion of the image"""
        if not self.original_image or not self.crop_rect:
            messagebox.showinfo("Info", "Please select an area to crop first.")
            return
            
        # Get crop coordinates
        x1, y1, x2, y2 = self.canvas.coords(self.crop_rect)
        
        # Convert to original image coordinates
        x1 = int(x1 / self.current_scale)
        y1 = int(y1 / self.current_scale)
        x2 = int(x2 / self.current_scale)
        y2 = int(y2 / self.current_scale)
        
        # Ensure correct order
        left = min(x1, x2)
        top = min(y1, y2)
        right = max(x1, x2)
        bottom = max(y1, y2)
        
        # Check if selection is valid
        if left == right or top == bottom:
            messagebox.showinfo("Info", "Invalid crop selection. Please select a larger area.")
            return
        
        # Crop the image
        cropped_image = self.original_image.crop((left, top, right, bottom))
        
        # Ask for save location
        file_path = filedialog.asksaveasfilename(
            title="Save Cropped Image",
            defaultextension=".png",
            filetypes=[
                ("PNG files", "*.png"),
                ("JPEG files", "*.jpg *.jpeg"),
                ("All Files", "*.*")
            ],
            initialfile=f"cropped_{os.path.basename(self.image_path)}"
        )
        
        if file_path:
            try:
                cropped_image.save(file_path)
                messagebox.showinfo("Success", f"Cropped image saved to:\n{file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save image: {str(e)}")
    
    def zoom_in(self):
        """Zoom in the image"""
        if not self.original_image:
            return
            
        self.current_scale *= 1.25
        self.update_display()
    
    def zoom_out(self):
        """Zoom out the image"""
        if not self.original_image:
            return
            
        self.current_scale /= 1.25
        self.current_scale = max(0.1, self.current_scale)  # Prevent too small scale
        self.update_display()
    
    def zoom_reset(self):
        """Reset zoom to 100%"""
        if not self.original_image:
            return
            
        self.current_scale = 1.0
        self.update_display()
    
    def on_mouse_wheel(self, event):
        """Handle mouse wheel event for zooming"""
        if not self.original_image:
            return
            
        # Different event structure for Windows vs Linux
        if event.num == 4 or (hasattr(event, 'delta') and event.delta > 0):
            self.current_scale *= 1.1
        elif event.num == 5 or (hasattr(event, 'delta') and event.delta < 0):
            self.current_scale /= 1.1
            self.current_scale = max(0.1, self.current_scale)
            
        self.update_display()
    
    def on_canvas_resize(self, event):
        """Handle canvas resize event"""
        if self.original_image:
            self.canvas.config(scrollregion=self.canvas.bbox(tk.ALL))

if __name__ == "__main__":
    root = tk.Tk()
    app = PhotoCropperApp(root)
    root.mainloop()
