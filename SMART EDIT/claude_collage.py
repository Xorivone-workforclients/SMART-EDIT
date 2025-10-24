import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk
import os
import math

class CollageApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Perfect Collage Maker")
        self.root.geometry("1200x800")
        
        # Paper formats in pixels (assuming 300 DPI)
        self.paper_formats = {
            "A4": (2480, 3508),  # 8.27" × 11.69" at 300 DPI
            "A3": (3508, 4961),  # 11.69" × 16.54" at 300 DPI
            "Letter": (2550, 3300),  # 8.5" × 11" at 300 DPI
            "Legal": (2550, 4200),  # 8.5" × 14" at 300 DPI
            "Square": (3000, 3000)   # 10" × 10" at 300 DPI
        }
        
        # Collage styles
        self.collage_styles = [
            "Grid",
            "Mosaic",
            "Horizontal Strip",
            "Vertical Strip",
            "Centered Focal",
            "Polaroid Style"
        ]
        
        self.selected_images = []
        self.thumbnail_size = (100, 100)
        self.current_paper = "A4"
        self.current_style = "Grid"
        self.canvas_image = None
        
        self.create_ui()
        
    def create_ui(self):
        # Create main frames
        control_frame = tk.Frame(self.root, padx=10, pady=10)
        control_frame.pack(side=tk.LEFT, fill=tk.Y)
        
        preview_frame = tk.Frame(self.root, bg="#eaeaea", padx=10, pady=10)
        preview_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # Controls
        tk.Label(control_frame, text="Collage Creator", font=("Arial", 16, "bold")).pack(pady=10)
        
        # Paper selection
        paper_frame = tk.LabelFrame(control_frame, text="Paper Size", padx=5, pady=5)
        paper_frame.pack(fill=tk.X, pady=5)
        
        self.paper_var = tk.StringVar(value="A4")
        for paper in self.paper_formats.keys():
            rb = tk.Radiobutton(paper_frame, text=paper, value=paper, variable=self.paper_var)
            rb.pack(anchor=tk.W)
            rb.config(command=self.update_preview)
        
        # Style selection
        style_frame = tk.LabelFrame(control_frame, text="Collage Style", padx=5, pady=5)
        style_frame.pack(fill=tk.X, pady=5)
        
        self.style_var = tk.StringVar(value="Grid")
        for style in self.collage_styles:
            rb = tk.Radiobutton(style_frame, text=style, value=style, variable=self.style_var)
            rb.pack(anchor=tk.W)
            rb.config(command=self.update_preview)
        
        # Image selection
        tk.Button(
            control_frame, 
            text="Add Images", 
            command=self.add_images,
            bg="#4CAF50", 
            fg="white", 
            padx=10, 
            pady=5
        ).pack(fill=tk.X, pady=5)
        
        tk.Button(
            control_frame, 
            text="Clear Images", 
            command=self.clear_images,
            bg="#f44336", 
            fg="white", 
            padx=10, 
            pady=5
        ).pack(fill=tk.X, pady=5)
        
        # Create collage
        tk.Button(
            control_frame, 
            text="Generate Collage", 
            command=self.generate_collage,
            bg="#2196F3", 
            fg="white", 
            font=("Arial", 12, "bold"),
            padx=10, 
            pady=10
        ).pack(fill=tk.X, pady=10)
        
        # Save collage
        tk.Button(
            control_frame, 
            text="Save Collage", 
            command=self.save_collage,
            bg="#FF9800", 
            fg="white", 
            padx=10, 
            pady=5
        ).pack(fill=tk.X, pady=5)
        
        # Selected images list
        images_frame = tk.LabelFrame(control_frame, text="Selected Images")
        images_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        self.images_canvas = tk.Canvas(images_frame)
        scrollbar = tk.Scrollbar(images_frame, orient=tk.VERTICAL, command=self.images_canvas.yview)
        self.images_canvas.configure(yscrollcommand=scrollbar.set)
        
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.images_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.thumbnail_frame = tk.Frame(self.images_canvas)
        self.images_canvas.create_window((0, 0), window=self.thumbnail_frame, anchor=tk.NW)
        self.thumbnail_frame.bind("<Configure>", lambda e: self.images_canvas.configure(
            scrollregion=self.images_canvas.bbox(tk.ALL)))
        
        # Preview area
        tk.Label(preview_frame, text="Preview", font=("Arial", 14, "bold")).pack(pady=5)
        
        self.canvas_frame = tk.Frame(preview_frame, bg="white")
        self.canvas_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.preview_canvas = tk.Canvas(self.canvas_frame, bg="white")
        self.preview_canvas.pack(fill=tk.BOTH, expand=True)
        
        # Progress bar
        self.progress_var = tk.DoubleVar()
        self.progress = ttk.Progressbar(preview_frame, orient=tk.HORIZONTAL, 
                                        length=100, mode='determinate', 
                                        variable=self.progress_var)
        self.progress.pack(fill=tk.X, pady=5)
        
    def add_images(self):
        filepaths = filedialog.askopenfilenames(
            title="Select Images",
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.bmp *.gif *.tiff")]
        )
        
        if not filepaths:
            return
            
        for filepath in filepaths:
            try:
                # Check if image can be opened
                img = Image.open(filepath)
                self.selected_images.append(filepath)
                
                # Create thumbnail
                img.thumbnail(self.thumbnail_size)
                photo = ImageTk.PhotoImage(img)
                
                # Create frame for this thumbnail
                thumb_frame = tk.Frame(self.thumbnail_frame)
                thumb_frame.pack(fill=tk.X, pady=2)
                
                tk.Label(thumb_frame, image=photo).pack(side=tk.LEFT)
                tk.Label(thumb_frame, text=os.path.basename(filepath), wraplength=150).pack(side=tk.LEFT, padx=5)
                
                # Keep reference to avoid garbage collection
                thumb_frame.image = photo
                
                # Remove button
                remove_btn = tk.Button(
                    thumb_frame, 
                    text="×", 
                    command=lambda fp=filepath, tf=thumb_frame: self.remove_image(fp, tf),
                    font=("Arial", 12),
                    bg="#f44336", 
                    fg="white"
                )
                remove_btn.pack(side=tk.RIGHT)
                
            except Exception as e:
                messagebox.showerror("Error", f"Could not load {os.path.basename(filepath)}: {e}")
        
        self.update_preview()
    
    def remove_image(self, filepath, thumb_frame):
        self.selected_images.remove(filepath)
        thumb_frame.destroy()
        self.update_preview()
    
    def clear_images(self):
        self.selected_images = []
        for widget in self.thumbnail_frame.winfo_children():
            widget.destroy()
        self.update_preview()
    
    def update_preview(self):
        self.current_paper = self.paper_var.get()
        self.current_style = self.style_var.get()
        
        if not self.selected_images:
            self.preview_canvas.delete("all")
            self.preview_canvas.create_text(
                self.preview_canvas.winfo_width() // 2,
                self.preview_canvas.winfo_height() // 2,
                text="Add images to create a collage",
                font=("Arial", 12)
            )
            return
        
        # Generate a small preview
        self.generate_collage(preview_only=True)
    
    def generate_collage(self, preview_only=False):
        if not self.selected_images:
            messagebox.showinfo("Info", "Please add images first")
            return
        
        # Get dimensions of selected paper
        canvas_width, canvas_height = self.paper_formats[self.current_paper]
        
        # For preview, scale down the dimensions to fit in the preview area
        if preview_only:
            scale_factor = min(
                (self.preview_canvas.winfo_width() or 600) / canvas_width,
                (self.preview_canvas.winfo_height() or 800) / canvas_height,
                1.0  # Cap at original size
            ) * 0.9  # Add some margin
            
            preview_width = int(canvas_width * scale_factor)
            preview_height = int(canvas_height * scale_factor)
        else:
            preview_width, preview_height = canvas_width, canvas_height
        
        # Create a blank canvas with white background
        collage = Image.new('RGB', (canvas_width, canvas_height), color='white')
        
        # Update progress bar
        self.progress_var.set(10)
        self.root.update_idletasks()
        
        try:
            # Apply selected style
            if self.current_style == "Grid":
                self.create_grid_collage(collage, preview_only)
            elif self.current_style == "Mosaic":
                self.create_mosaic_collage(collage, preview_only)
            elif self.current_style == "Horizontal Strip":
                self.create_strip_collage(collage, True, preview_only)
            elif self.current_style == "Vertical Strip":
                self.create_strip_collage(collage, False, preview_only)
            elif self.current_style == "Centered Focal":
                self.create_centered_focal_collage(collage, preview_only)
            elif self.current_style == "Polaroid Style":
                self.create_polaroid_style_collage(collage, preview_only)
        except Exception as e:
            messagebox.showerror("Error", f"Error generating collage: {e}")
            self.progress_var.set(0)
            return
        
        # Update progress
        self.progress_var.set(90)
        self.root.update_idletasks()
        
        # Scale down for preview if needed
        if preview_only:
            collage = collage.resize((preview_width, preview_height), Image.LANCZOS)
        
        # Display on canvas
        self.canvas_image = ImageTk.PhotoImage(collage)
        self.preview_canvas.delete("all")
        self.preview_canvas.create_image(
            (self.preview_canvas.winfo_width() or preview_width) // 2,
            (self.preview_canvas.winfo_height() or preview_height) // 2,
            image=self.canvas_image, 
            anchor=tk.CENTER
        )
        
        # Store the full-size collage for saving
        if not preview_only:
            self.full_collage = collage
            messagebox.showinfo("Success", "Collage generated successfully!")
        
        # Reset progress
        self.progress_var.set(100)
        self.root.after(500, lambda: self.progress_var.set(0))
    
    def create_grid_collage(self, collage, preview_only):
        """Create a grid-style collage"""
        num_images = len(self.selected_images)
        canvas_width, canvas_height = collage.size
        
        # Calculate grid dimensions
        grid_size = math.ceil(math.sqrt(num_images))
        rows = math.ceil(num_images / grid_size)
        cols = grid_size
        
        # Calculate image size with margins
        margin = int(canvas_width * 0.02)  # 2% margin
        img_width = (canvas_width - margin * (cols + 1)) // cols
        img_height = (canvas_height - margin * (rows + 1)) // rows
        
        # Place images in grid
        for i, img_path in enumerate(self.selected_images):
            if i >= rows * cols:
                break
                
            row = i // cols
            col = i % cols
            
            try:
                img = Image.open(img_path)
                
                # Resize image to fit in grid cell while preserving aspect ratio
                img = self.resize_image(img, img_width, img_height)
                
                # Calculate position
                x = margin + col * (img_width + margin)
                y = margin + row * (img_height + margin)
                
                # Paste image onto collage
                collage.paste(img, (x, y))
                
                # Update progress
                progress = 10 + (i + 1) / num_images * 80
                self.progress_var.set(progress)
                if not preview_only:
                    self.root.update_idletasks()
                    
            except Exception as e:
                print(f"Error processing image {img_path}: {e}")
    
    def create_mosaic_collage(self, collage, preview_only):
        """Create a mosaic-style collage with different sized images"""
        num_images = len(self.selected_images)
        canvas_width, canvas_height = collage.size
        
        if num_images <= 1:
            # Just center the single image
            self.create_grid_collage(collage, preview_only)
            return
        
        # Define different layouts based on number of images
        if num_images <= 3:
            # Simple layout for 2-3 images
            regions = self.simple_mosaic_layout(num_images, canvas_width, canvas_height)
        else:
            # Complex layout for 4+ images
            regions = self.complex_mosaic_layout(num_images, canvas_width, canvas_height)
        
        # Place images in their regions
        for i, (img_path, region) in enumerate(zip(self.selected_images, regions)):
            if i >= len(regions):
                break
                
            try:
                x, y, width, height = region
                img = Image.open(img_path)
                
                # Resize image to fit region while preserving aspect ratio
                img = self.resize_image(img, width, height)
                
                # Center image in region
                paste_x = x + (width - img.width) // 2
                paste_y = y + (height - img.height) // 2
                
                # Paste image onto collage
                collage.paste(img, (paste_x, paste_y))
                
                # Update progress
                progress = 10 + (i + 1) / num_images * 80
                self.progress_var.set(progress)
                if not preview_only:
                    self.root.update_idletasks()
                    
            except Exception as e:
                print(f"Error processing image {img_path}: {e}")
    
    def simple_mosaic_layout(self, num_images, width, height):
        """Generate simple layout for 2-3 images"""
        margin = int(width * 0.02)
        regions = []
        
        if num_images == 2:
            # Two equal halves (side by side)
            img_width = (width - margin * 3) // 2
            img_height = height - margin * 2
            regions = [
                (margin, margin, img_width, img_height),
                (margin * 2 + img_width, margin, img_width, img_height)
            ]
        elif num_images == 3:
            # One large image on left, two stacked on right
            left_width = (width - margin * 3) // 2
            right_width = left_width
            full_height = height - margin * 2
            half_height = (full_height - margin) // 2
            
            regions = [
                (margin, margin, left_width, full_height),  # Left: full height
                (margin * 2 + left_width, margin, right_width, half_height),  # Top right
                (margin * 2 + left_width, margin * 2 + half_height, right_width, half_height)  # Bottom right
            ]
            
        return regions
    
    def complex_mosaic_layout(self, num_images, width, height):
        """Generate complex layout for 4+ images"""
        margin = int(width * 0.02)
        regions = []
        
        # Create a visually pleasing layout based on number of images
        if num_images <= 6:
            # 2x3 grid with varying sizes
            third_width = (width - margin * 4) // 3
            half_height = (height - margin * 3) // 2
            
            if num_images == 4:
                regions = [
                    (margin, margin, third_width * 2 + margin, half_height),  # Top left (large)
                    (margin * 3 + third_width * 2, margin, third_width, half_height),  # Top right
                    (margin, margin * 2 + half_height, third_width, half_height),  # Bottom left
                    (margin * 2 + third_width, margin * 2 + half_height, third_width * 2 + margin, half_height)  # Bottom right (large)
                ]
            elif num_images == 5:
                regions = [
                    (margin, margin, third_width * 2 + margin, half_height),  # Top left (large)
                    (margin * 3 + third_width * 2, margin, third_width, half_height // 2),  # Top right (small)
                    (margin * 3 + third_width * 2, margin * 2 + half_height // 2, third_width, half_height // 2),  # Middle right (small)
                    (margin, margin * 2 + half_height, third_width, half_height),  # Bottom left
                    (margin * 2 + third_width, margin * 2 + half_height, third_width * 2 + margin, half_height)  # Bottom right (large)
                ]
            else:  # 6 images
                regions = [
                    (margin, margin, third_width * 2 + margin, half_height),  # Top left (large)
                    (margin * 3 + third_width * 2, margin, third_width, half_height // 2),  # Top right (small)
                    (margin * 3 + third_width * 2, margin * 2 + half_height // 2, third_width, half_height // 2),  # Middle right (small)
                    (margin, margin * 2 + half_height, third_width, half_height),  # Bottom left
                    (margin * 2 + third_width, margin * 2 + half_height, third_width, half_height),  # Bottom middle
                    (margin * 3 + third_width * 2, margin * 2 + half_height, third_width, half_height)  # Bottom right
                ]
        else:
            # For more images, create a more uniform grid
            grid_size = math.ceil(math.sqrt(num_images))
            rows = math.ceil(num_images / grid_size)
            cols = grid_size
            
            cell_width = (width - margin * (cols + 1)) // cols
            cell_height = (height - margin * (rows + 1)) // rows
            
            for i in range(num_images):
                row = i // cols
                col = i % cols
                
                x = margin + col * (cell_width + margin)
                y = margin + row * (cell_height + margin)
                
                regions.append((x, y, cell_width, cell_height))
        
        return regions
    
    def create_strip_collage(self, collage, horizontal, preview_only):
        """Create a strip-style collage (horizontal or vertical)"""
        num_images = len(self.selected_images)
        canvas_width, canvas_height = collage.size
        margin = int(canvas_width * 0.02)  # 2% margin
        
        if horizontal:
            # Horizontal strip
            img_height = canvas_height - margin * 2
            img_width = (canvas_width - margin * (num_images + 1)) // num_images
            
            for i, img_path in enumerate(self.selected_images):
                try:
                    img = Image.open(img_path)
                    img = self.resize_image(img, img_width, img_height)
                    
                    x = margin + i * (img_width + margin)
                    y = margin + (img_height - img.height) // 2
                    
                    collage.paste(img, (x, y))
                    
                    # Update progress
                    progress = 10 + (i + 1) / num_images * 80
                    self.progress_var.set(progress)
                    if not preview_only:
                        self.root.update_idletasks()
                        
                except Exception as e:
                    print(f"Error processing image {img_path}: {e}")
        else:
            # Vertical strip
            img_width = canvas_width - margin * 2
            img_height = (canvas_height - margin * (num_images + 1)) // num_images
            
            for i, img_path in enumerate(self.selected_images):
                try:
                    img = Image.open(img_path)
                    img = self.resize_image(img, img_width, img_height)
                    
                    x = margin + (img_width - img.width) // 2
                    y = margin + i * (img_height + margin)
                    
                    collage.paste(img, (x, y))
                    
                    # Update progress
                    progress = 10 + (i + 1) / num_images * 80
                    self.progress_var.set(progress)
                    if not preview_only:
                        self.root.update_idletasks()
                        
                except Exception as e:
                    print(f"Error processing image {img_path}: {e}")
    
    def create_centered_focal_collage(self, collage, preview_only):
        """Create a collage with one central focal image and others around it"""
        num_images = len(self.selected_images)
        canvas_width, canvas_height = collage.size
        margin = int(canvas_width * 0.02)  # 2% margin
        
        if num_images <= 1:
            # Just center the single image
            self.create_grid_collage(collage, preview_only)
            return
        
        # First image is the focal one (center and larger)
        focal_width = canvas_width // 2
        focal_height = canvas_height // 2
        
        # Place focal image in center
        try:
            focal_img = Image.open(self.selected_images[0])
            focal_img = self.resize_image(focal_img, focal_width, focal_height)
            
            focal_x = (canvas_width - focal_img.width) // 2
            focal_y = (canvas_height - focal_img.height) // 2
            
            collage.paste(focal_img, (focal_x, focal_y))
            
            # Update progress
            self.progress_var.set(50)
            if not preview_only:
                self.root.update_idletasks()
        except Exception as e:
            print(f"Error processing focal image: {e}")
        
        # Place other images around the focal one
        if num_images > 1:
            # Calculate smaller image dimensions
            small_size = min(canvas_width, canvas_height) // 4
            
            # Calculate positions around the center
            angles = [i * (360 / (num_images - 1)) for i in range(num_images - 1)]
            radius = min(canvas_width, canvas_height) * 0.35  # Distance from center
            
            for i, angle in enumerate(angles):
                try:
                    img_path = self.selected_images[i + 1]  # Skip the first (focal) image
                    img = Image.open(img_path)
                    img = self.resize_image(img, small_size, small_size)
                    
                    # Calculate position based on angle
                    radian = math.radians(angle)
                    x = int(canvas_width / 2 + radius * math.cos(radian) - img.width / 2)
                    y = int(canvas_height / 2 + radius * math.sin(radian) - img.height / 2)
                    
                    collage.paste(img, (x, y))
                    
                    # Update progress
                    progress = 50 + (i + 1) / (num_images - 1) * 40
                    self.progress_var.set(progress)
                    if not preview_only:
                        self.root.update_idletasks()
                        
                except Exception as e:
                    print(f"Error processing image {i+1}: {e}")
    
    def create_polaroid_style_collage(self, collage, preview_only):
        """Create a collage with images in polaroid-style frames"""
        num_images = len(self.selected_images)
        canvas_width, canvas_height = collage.size
        
        # Polaroid dimensions (aspect ratio ~5:6)
        polaroid_width = canvas_width // 3
        polaroid_height = int(polaroid_width * 1.2)
        frame_color = (250, 250, 250)  # Slightly off-white
        border_size = int(polaroid_width * 0.08)  # Border size
        bottom_padding = int(polaroid_width * 0.25)  # Extra space at bottom for caption
        
        # Determine layout based on number of images
        positions = []
        
        if num_images <= 6:
            # Create a more scattered, slightly tilted layout
            base_positions = [
                (canvas_width * 0.2, canvas_height * 0.2),
                (canvas_width * 0.5, canvas_height * 0.25),
                (canvas_width * 0.75, canvas_height * 0.3),
                (canvas_width * 0.15, canvas_height * 0.6),
                (canvas_width * 0.45, canvas_height * 0.65),
                (canvas_width * 0.7, canvas_height * 0.55)
            ]
            
            # Use as many positions as needed
            positions = base_positions[:num_images]
        else:
            # Grid layout for many images
            grid_size = math.ceil(math.sqrt(num_images))
            rows = math.ceil(num_images / grid_size)
            cols = grid_size
            
            margin_x = (canvas_width - cols * polaroid_width) // (cols + 1)
            margin_y = (canvas_height - rows * polaroid_height) // (rows + 1)
            
            for i in range(num_images):
                row = i // cols
                col = i % cols
                
                x = margin_x + col * (polaroid_width + margin_x)
                y = margin_y + row * (polaroid_height + margin_y)
                
                positions.append((x, y))
        
        # Create and place polaroid frames
        for i, (img_path, pos) in enumerate(zip(self.selected_images, positions)):
            try:
                # Create polaroid frame
                polaroid = Image.new('RGB', (polaroid_width, polaroid_height), frame_color)
                
                # Open and resize image to fit in frame
                img = Image.open(img_path)
                image_width = polaroid_width - (2 * border_size)
                image_height = polaroid_height - bottom_padding - (2 * border_size)
                img = self.resize_image(img, image_width, image_height)
                
                # Paste image onto polaroid frame
                img_x = (polaroid_width - img.width) // 2
                img_y = border_size
                polaroid.paste(img, (img_x, img_y))
                
                # Add slight rotation for realistic effect
                if num_images <= 6:  # Only rotate if in scattered layout
                    angle = (i % 3 - 1) * 5  # -5, 0, or 5 degrees rotation
                    polaroid = polaroid.rotate(angle, resample=Image.BICUBIC, expand=True)
                
                # Place polaroid on canvas
                x, y = pos
                x = max(0, min(canvas_width - polaroid.width, int(x - polaroid.width / 2)))
                y = max(0, min(canvas_height - polaroid.height, int(y - polaroid.height / 2)))
                
                collage.paste(polaroid, (x, y))
                
                # Update progress
                progress = 10 + (i + 1) / num_images * 80
                self.progress_var.set(progress)
                if not preview_only:
                    self.root.update_idletasks()
                    
            except Exception as e:
                print(f"Error processing image {img_path}: {e}")
    
    def resize_image(self, img, target_width, target_height):
        """Resize image to fit within target dimensions while preserving aspect ratio"""
        width, height = img.size
        aspect = width / height
        
        if width > target_width or height > target_height:
            if width / target_width > height / target_height:
                new_width = target_width
                new_height = int(new_width / aspect)
            else:
                new_height = target_height
                new_width = int(new_height * aspect)
            
            img = img.resize((new_width, new_height), Image.LANCZOS)
        
        return img
    
    def save_collage(self):
        if not hasattr(self, 'full_collage'):
            messagebox.showinfo("Info", "Please generate a collage first")
            return
        
        filename = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[
                ("PNG files", "*.png"),
                ("JPEG files", "*.jpg"),
                ("All files", "*.*")
            ],
            title="Save Collage"
        )
        
        if not filename:
            return
        
        try:
            # Save with appropriate format based on extension
            self.full_collage.save(filename)
            messagebox.showinfo("Success", f"Collage saved to {filename}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save collage: {e}")
            
# Create a function to get the CollageApp instance that can be called from external apps
def get_collage_maker_instance(parent_window=None):
    """
    Creates and returns an instance of the CollageApp.
    Can be called from another application to integrate the collage maker.
    
    Args:
        parent_window: The parent tkinter window/frame to embed the collage maker
                      If None, creates a standalone window
    
    Returns:
        CollageApp instance
    """
    if parent_window:
        # Create as a child window/frame
        frame = tk.Frame(parent_window)
        app = CollageApp(frame)
        return app
    else:
        # Create standalone window
        root = tk.Tk()
        app = CollageApp(root)
        return app

# Function to create a collage button for integration with other apps
def create_collage_button(parent_window, command_callback=None):
    """
    Creates a button that can be added to another application to launch the collage maker.
    
    Args:
        parent_window: The parent window where the button will be placed
        command_callback: Optional callback function when button is pressed
                         If None, opens the collage maker in a new window
    
    Returns:
        Button widget that can be placed in the parent application
    """
    if command_callback is None:
        # Default behavior: open collage maker in new window
        def default_callback():
            top = tk.Toplevel(parent_window)
            top.title("Collage Maker")
            top.geometry("1200x800")
            app = CollageApp(top)
            top.focus_set()
            
        command_callback = default_callback
    
    button = tk.Button(
        parent_window,
        text="Create Collage",
        command=command_callback,
        bg="#2196F3",
        fg="white",
        font=("Arial", 12),
        padx=10,
        pady=5
    )
    
    return button

# Function to run the app in standalone mode
def run_standalone():
    root = tk.Tk()
    app = CollageApp(root)
    root.mainloop()

# Main entry point when the script is run directly
if __name__ == "__main__":
    run_standalone()