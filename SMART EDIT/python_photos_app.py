import os
import sqlite3
from datetime import datetime
from tkinter import *
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk, ImageEnhance, ImageFilter
import cv2
import face_recognition
import numpy as np
import threading
import json

class PythonPhotosApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Python Photos App")
        self.root.geometry("1200x800")
        
        # Database setup
        self.setup_database()
        
        # Current state variables
        self.current_image_path = None
        self.current_image = None
        self.current_image_display = None
        self.image_library = []
        self.albums = {}
        self.people = {}
        
        # UI setup
        self.setup_ui()
        
        # Load initial library
        self.load_library()
    
    def setup_database(self):
        """Create and setup SQLite database for photo management"""
        self.conn = sqlite3.connect('photos_app.db')
        self.cursor = self.conn.cursor()
        
        # Create tables if they don't exist
        self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS photos (
            id INTEGER PRIMARY KEY,
            path TEXT NOT NULL,
            filename TEXT NOT NULL,
            date_taken TEXT,
            date_added TEXT NOT NULL,
            width INTEGER,
            height INTEGER,
            size INTEGER,
            favorite BOOLEAN DEFAULT 0,
            metadata TEXT
        )
        ''')
        
        self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS albums (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            date_created TEXT NOT NULL
        )
        ''')
        
        self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS album_photos (
            album_id INTEGER,
            photo_id INTEGER,
            FOREIGN KEY (album_id) REFERENCES albums (id),
            FOREIGN KEY (photo_id) REFERENCES photos (id),
            PRIMARY KEY (album_id, photo_id)
        )
        ''')
        
        self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS people (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            face_encoding BLOB
        )
        ''')
        
        self.cursor.execute('''
        CREATE TABLE IF NOT EXISTS photo_people (
            photo_id INTEGER,
            person_id INTEGER,
            FOREIGN KEY (photo_id) REFERENCES photos (id),
            FOREIGN KEY (person_id) REFERENCES people (id),
            PRIMARY KEY (photo_id, person_id)
        )
        ''')
        
        self.conn.commit()
    
    def setup_ui(self):
        """Setup the user interface"""
        # Main frame layout
        self.main_frame = Frame(self.root)
        self.main_frame.pack(fill=BOTH, expand=True)
        
        # Left sidebar for navigation
        self.sidebar = Frame(self.main_frame, width=200, bg="#f0f0f0")
        self.sidebar.pack(side=LEFT, fill=Y)
        
        # Sidebar buttons
        self.btn_all_photos = Button(self.sidebar, text="All Photos", command=self.show_all_photos, width=20)
        self.btn_all_photos.pack(pady=5)
        
        self.btn_albums = Button(self.sidebar, text="Albums", command=self.show_albums, width=20)
        self.btn_albums.pack(pady=5)
        
        self.btn_people = Button(self.sidebar, text="People", command=self.show_people, width=20)
        self.btn_people.pack(pady=5)
        
        self.btn_import = Button(self.sidebar, text="Import Photos", command=self.import_photos, width=20)
        self.btn_import.pack(pady=5)
        
        # Main content area
        self.content_frame = Frame(self.main_frame)
        self.content_frame.pack(side=RIGHT, fill=BOTH, expand=True)
        
        # Thumbnail grid view
        self.grid_frame = Frame(self.content_frame)
        self.grid_frame.pack(fill=BOTH, expand=True)
        
        # Canvas for thumbnails with scrollbar
        self.canvas = Canvas(self.grid_frame)
        self.scrollbar = Scrollbar(self.grid_frame, orient=VERTICAL, command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        
        self.scrollbar.pack(side=RIGHT, fill=Y)
        self.canvas.pack(side=LEFT, fill=BOTH, expand=True)
        
        self.thumbnail_frame = Frame(self.canvas)
        self.canvas.create_window((0, 0), window=self.thumbnail_frame, anchor=NW)
        self.thumbnail_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        
        # Editing controls (initially hidden)
        self.editing_frame = Frame(self.content_frame)
        
        # Editing buttons
        edit_buttons_frame = Frame(self.editing_frame)
        edit_buttons_frame.pack(side=TOP, fill=X)
        
        self.btn_crop = Button(edit_buttons_frame, text="Crop", command=self.crop_image)
        self.btn_crop.pack(side=LEFT, padx=5)
        
        self.btn_rotate = Button(edit_buttons_frame, text="Rotate", command=self.rotate_image)
        self.btn_rotate.pack(side=LEFT, padx=5)
        
        self.btn_enhance = Button(edit_buttons_frame, text="Auto Enhance", command=self.auto_enhance)
        self.btn_enhance.pack(side=LEFT, padx=5)
        
        self.btn_filter = Button(edit_buttons_frame, text="Filters", command=self.show_filters)
        self.btn_filter.pack(side=LEFT, padx=5)
        
        self.btn_save = Button(edit_buttons_frame, text="Save", command=self.save_edits)
        self.btn_save.pack(side=LEFT, padx=5)
        
        self.btn_cancel = Button(edit_buttons_frame, text="Cancel", command=self.cancel_edits)
        self.btn_cancel.pack(side=LEFT, padx=5)
        
        # Image display area
        self.image_label = Label(self.editing_frame)
        self.image_label.pack(fill=BOTH, expand=True, pady=10)
        
        # Adjustment sliders frame
        self.adjustment_frame = Frame(self.editing_frame)
        self.adjustment_frame.pack(fill=X, pady=5)
        
        # Brightness adjustment
        Label(self.adjustment_frame, text="Brightness:").grid(row=0, column=0, padx=5)
        self.brightness_var = DoubleVar(value=1.0)
        self.brightness_slider = Scale(self.adjustment_frame, from_=0.0, to=2.0, resolution=0.1,
                                      orient=HORIZONTAL, variable=self.brightness_var,
                                      command=self.update_preview)
        self.brightness_slider.grid(row=0, column=1, padx=5, sticky=EW)
        
        # Contrast adjustment
        Label(self.adjustment_frame, text="Contrast:").grid(row=1, column=0, padx=5)
        self.contrast_var = DoubleVar(value=1.0)
        self.contrast_slider = Scale(self.adjustment_frame, from_=0.0, to=2.0, resolution=0.1,
                                    orient=HORIZONTAL, variable=self.contrast_var,
                                    command=self.update_preview)
        self.contrast_slider.grid(row=1, column=1, padx=5, sticky=EW)
        
        # Search functionality
        self.search_frame = Frame(self.content_frame)
        self.search_frame.pack(side=TOP, fill=X)
        
        Label(self.search_frame, text="Search:").pack(side=LEFT, padx=5)
        self.search_var = StringVar()
        self.search_entry = Entry(self.search_frame, textvariable=self.search_var, width=30)
        self.search_entry.pack(side=LEFT, padx=5)
        self.search_entry.bind("<Return>", self.search_photos)
        
        Button(self.search_frame, text="Search", command=self.search_photos).pack(side=LEFT, padx=5)
    
    def load_library(self):
        """Load the photo library from the database"""
        self.cursor.execute("SELECT id, path, filename FROM photos ORDER BY date_added DESC")
        self.image_library = self.cursor.fetchall()
        self.display_thumbnails()
    
    def display_thumbnails(self):
        """Display thumbnails of photos in the grid view"""
        # Clear existing thumbnails
        for widget in self.thumbnail_frame.winfo_children():
            widget.destroy()
        
        # Display thumbnails in a grid
        row, col = 0, 0
        max_cols = 4  # Number of thumbnails per row
        
        for img_id, img_path, img_name in self.image_library:
            if os.path.exists(img_path):
                try:
                    # Load and resize image for thumbnail
                    img = Image.open(img_path)
                    img.thumbnail((200, 200))
                    photo = ImageTk.PhotoImage(img)
                    
                    # Create frame for thumbnail
                    thumb_frame = Frame(self.thumbnail_frame, padx=5, pady=5)
                    thumb_frame.grid(row=row, column=col, padx=10, pady=10)
                    
                    # Display thumbnail
                    lbl = Label(thumb_frame, image=photo)
                    lbl.image = photo  # Keep a reference
                    lbl.pack()
                    
                    # Add caption with filename
                    Label(thumb_frame, text=img_name[:20] + "..." if len(img_name) > 20 else img_name).pack()
                    
                    # Bind click event
                    lbl.bind("<Button-1>", lambda e, path=img_path, id=img_id: self.open_image(path, id))
                    
                    # Update grid position
                    col += 1
                    if col >= max_cols:
                        col = 0
                        row += 1
                except Exception as e:
                    print(f"Error loading {img_path}: {e}")
        
        # Update scroll region
        self.thumbnail_frame.update_idletasks()
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
    
    def import_photos(self):
        """Import photos from the file system"""
        file_paths = filedialog.askopenfilenames(
            title="Select Photos to Import",
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.gif *.bmp *.tiff *.webp")]
        )
        
        if file_paths:
            count = 0
            for path in file_paths:
                try:
                    # Get file information
                    filename = os.path.basename(path)
                    file_stat = os.stat(path)
                    date_added = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    
                    # Get image dimensions
                    with Image.open(path) as img:
                        width, height = img.size
                    
                    # Extract EXIF data for date taken if available
                    date_taken = None
                    try:
                        img = Image.open(path)
                        exif_data = img._getexif()
                        if exif_data and 36867 in exif_data:  # DateTimeOriginal tag
                            date_taken = exif_data[36867]
                    except:
                        pass
                    
                    # Store basic metadata as JSON
                    metadata = json.dumps({
                        'file_size': file_stat.st_size,
                        'creation_time': datetime.fromtimestamp(file_stat.st_ctime).strftime("%Y-%m-%d %H:%M:%S"),
                        'modification_time': datetime.fromtimestamp(file_stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
                    })
                    
                    # Add to database
                    self.cursor.execute("""
                    INSERT INTO photos (path, filename, date_taken, date_added, width, height, size, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (path, filename, date_taken, date_added, width, height, file_stat.st_size, metadata))
                    
                    count += 1
                    
                    # Start face detection in a separate thread
                    threading.Thread(target=self.detect_faces, args=(path, self.cursor.lastrowid)).start()
                    
                except Exception as e:
                    print(f"Error importing {path}: {e}")
            
            self.conn.commit()
            messagebox.showinfo("Import Complete", f"Successfully imported {count} photos.")
            
            # Reload library
            self.load_library()
    
    def detect_faces(self, image_path, photo_id):
        """Detect faces in the image and store encodings"""
        try:
            # Load image
            image = face_recognition.load_image_file(image_path)
            
            # Find face locations and encodings
            face_locations = face_recognition.face_locations(image)
            face_encodings = face_recognition.face_encodings(image, face_locations)
            
            if face_encodings:
                # Compare with known faces or create new entries
                self.cursor.execute("SELECT id, face_encoding FROM people")
                known_people = self.cursor.fetchall()
                
                for face_encoding in face_encodings:
                    matched = False
                    
                    for person_id, known_encoding in known_people:
                        if known_encoding:
                            known_encoding = np.frombuffer(known_encoding, dtype=np.float64)
                            # Compare face encodings
                            results = face_recognition.compare_faces([known_encoding], face_encoding, tolerance=0.6)
                            
                            if results[0]:
                                # Match found, link photo to person
                                self.cursor.execute("""
                                INSERT OR IGNORE INTO photo_people (photo_id, person_id)
                                VALUES (?, ?)
                                """, (photo_id, person_id))
                                matched = True
                                break
                    
                    if not matched:
                        # New face, create temporary person entry
                        temp_name = f"Person {len(known_people) + 1}"
                        self.cursor.execute("""
                        INSERT INTO people (name, face_encoding)
                        VALUES (?, ?)
                        """, (temp_name, face_encoding.tobytes()))
                        
                        new_person_id = self.cursor.lastrowid
                        
                        # Link photo to the new person
                        self.cursor.execute("""
                        INSERT INTO photo_people (photo_id, person_id)
                        VALUES (?, ?)
                        """, (photo_id, new_person_id))
                
                self.conn.commit()
        except Exception as e:
            print(f"Error in face detection for {image_path}: {e}")
    
    def open_image(self, path, photo_id):
        """Open and display an image for viewing/editing"""
        if os.path.exists(path):
            try:
                # Hide thumbnails and show editing view
                self.grid_frame.pack_forget()
                self.editing_frame.pack(fill=BOTH, expand=True)
                
                # Load and display image
                self.current_image_path = path
                self.current_photo_id = photo_id
                self.original_image = Image.open(path)
                
                # Resize for display if needed
                self.current_image = self.original_image.copy()
                self.display_image()
                
                # Reset sliders
                self.brightness_var.set(1.0)
                self.contrast_var.set(1.0)
                
            except Exception as e:
                messagebox.showerror("Error", f"Could not open image: {e}")
    
    def display_image(self):
        """Display the current image on the screen"""
        # Get screen dimensions and resize image to fit
        screen_width = self.editing_frame.winfo_width() - 20
        screen_height = self.editing_frame.winfo_height() - 150
        
        if screen_width <= 1 or screen_height <= 1:  # Not yet fully rendered
            screen_width = 800
            screen_height = 600
        
        img = self.current_image.copy()
        img.thumbnail((screen_width, screen_height))
        
        # Convert to PhotoImage and display
        self.current_image_display = ImageTk.PhotoImage(img)
        self.image_label.config(image=self.current_image_display)
    
    def update_preview(self, *args):
        """Update image preview based on current adjustments"""
        if self.current_image and self.original_image:
            # Apply brightness
            img = ImageEnhance.Brightness(self.original_image).enhance(self.brightness_var.get())
            
            # Apply contrast
            img = ImageEnhance.Contrast(img).enhance(self.contrast_var.get())
            
            # Update current image and display
            self.current_image = img
            self.display_image()
    
    def rotate_image(self):
        """Rotate the image 90 degrees clockwise"""
        if self.current_image:
            self.current_image = self.current_image.transpose(Image.ROTATE_90)
            self.display_image()
    
    def crop_image(self):
        """Open crop interface"""
        # This would need a more complex implementation with canvas and mouse events
        messagebox.showinfo("Not Implemented", "Crop functionality would be implemented here")
    
    def auto_enhance(self):
        """Apply automatic enhancement to the image"""
        if self.current_image and self.original_image:
            # Auto-contrast
            img = ImageOps.autocontrast(self.original_image)
            
            # Sharpen a bit
            img = img.filter(ImageFilter.SHARPEN)
            
            # Update current image and display
            self.current_image = img
            self.display_image()
    
    def show_filters(self):
        """Show available filters for the image"""
        if not self.current_image:
            return
            
        # Create a dialog for filters
        filter_window = Toplevel(self.root)
        filter_window.title("Apply Filters")
        filter_window.geometry("600x400")
        
        # Create a frame to hold filter thumbnails
        filter_frame = Frame(filter_window)
        filter_frame.pack(fill=BOTH, expand=True)
        
        # Define filters
        filters = [
            ("Original", lambda img: img),
            ("Grayscale", lambda img: img.convert("L").convert("RGB")),
            ("Sepia", self.sepia_filter),
            ("Blur", lambda img: img.filter(ImageFilter.BLUR)),
            ("Contour", lambda img: img.filter(ImageFilter.CONTOUR)),
            ("Detail", lambda img: img.filter(ImageFilter.DETAIL)),
            ("Edge Enhance", lambda img: img.filter(ImageFilter.EDGE_ENHANCE)),
            ("Emboss", lambda img: img.filter(ImageFilter.EMBOSS)),
            ("Sharpen", lambda img: img.filter(ImageFilter.SHARPEN)),
            ("Smooth", lambda img: img.filter(ImageFilter.SMOOTH))
        ]
        
        # Create thumbnail for each filter
        row, col = 0, 0
        max_cols = 5
        
        thumbnail_size = (100, 100)
        for name, filter_func in filters:
            # Apply filter to thumbnail
            img = self.original_image.copy()
            img.thumbnail(thumbnail_size)
            filtered = filter_func(img)
            
            # Convert to PhotoImage
            photo = ImageTk.PhotoImage(filtered)
            
            # Create frame for thumbnail
            frame = Frame(filter_frame, padx=5, pady=5)
            frame.grid(row=row, column=col, padx=5, pady=5)
            
            # Display thumbnail
            lbl = Label(frame, image=photo)
            lbl.image = photo  # Keep a reference
            lbl.pack()
            
            # Add filter name
            Label(frame, text=name).pack()
            
            # Bind click event
            lbl.bind("<Button-1>", lambda e, f=filter_func: self.apply_filter(f))
            
            # Update grid position
            col += 1
            if col >= max_cols:
                col = 0
                row += 1
    
    def sepia_filter(self, img):
        """Apply sepia filter to an image"""
        img = img.convert("RGB")
        result = Image.new("RGB", img.size)
        
        for x in range(img.width):
            for y in range(img.height):
                r, g, b = img.getpixel((x, y))
                new_r = int(min(255, r * 0.393 + g * 0.769 + b * 0.189))
                new_g = int(min(255, r * 0.349 + g * 0.686 + b * 0.168))
                new_b = int(min(255, r * 0.272 + g * 0.534 + b * 0.131))
                result.putpixel((x, y), (new_r, new_g, new_b))
        
        return result
    
    def apply_filter(self, filter_func):
        """Apply selected filter to the current image"""
        if self.current_image and self.original_image:
            self.current_image = filter_func(self.original_image.copy())
            self.display_image()
    
    def save_edits(self):
        """Save edited image"""
        if self.current_image:
            try:
                # Ask for save location
                save_path = filedialog.asksaveasfilename(
                    defaultextension=".jpg",
                    filetypes=[("JPEG files", "*.jpg"), ("PNG files", "*.png"), ("All files", "*.*")],
                    initialfile=os.path.basename(self.current_image_path)
                )
                
                if save_path:
                    # Save image
                    self.current_image.save(save_path)
                    messagebox.showinfo("Success", "Image saved successfully.")
                    
                    # Add to library if it's a new file
                    if save_path != self.current_image_path:
                        filename = os.path.basename(save_path)
                        date_added = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        width, height = self.current_image.size
                        
                        self.cursor.execute("""
                        INSERT INTO photos (path, filename, date_added, width, height)
                        VALUES (?, ?, ?, ?, ?)
                        """, (save_path, filename, date_added, width, height))
                        
                        self.conn.commit()
                        self.load_library()
                    
                    # Return to gallery view
                    self.cancel_edits()
            
            except Exception as e:
                messagebox.showerror("Error", f"Could not save image: {e}")
    
    def cancel_edits(self):
        """Cancel editing and return to gallery view"""
        self.editing_frame.pack_forget()
        self.grid_frame.pack(fill=BOTH, expand=True)
        self.current_image = None
        self.current_image_path = None
    
    def show_all_photos(self):
        """Show all photos in the library"""
        self.cursor.execute("SELECT id, path, filename FROM photos ORDER BY date_added DESC")
        self.image_library = self.cursor.fetchall()
        self.display_thumbnails()
    
    def show_albums(self):
        """Show albums and their photos"""
        # Clear current view
        self.editing_frame.pack_forget()
        self.grid_frame.pack(fill=BOTH, expand=True)
        
        # Clear existing thumbnails
        for widget in self.thumbnail_frame.winfo_children():
            widget.destroy()
        
        # Get all albums
        self.cursor.execute("SELECT id, name FROM albums ORDER BY name")
        albums = self.cursor.fetchall()
        
        if not albums:
            lbl = Label(self.thumbnail_frame, text="No albums found. Create your first album!")
            lbl.pack(pady=20)
            
            # Add button to create new album
            btn = Button(self.thumbnail_frame, text="Create Album", command=self.create_album)
            btn.pack()
            return
        
        # Display albums as a grid
        row, col = 0, 0
        max_cols = 4
        
        for album_id, album_name in albums:
            # Get album cover (first photo)
            self.cursor.execute("""
            SELECT p.path FROM photos p
            JOIN album_photos ap ON p.id = ap.photo_id
            WHERE ap.album_id = ?
            ORDER BY p.date_added DESC
            LIMIT 1
            """, (album_id,))
            
            result = self.cursor.fetchone()
            cover_path = result[0] if result else None
            
            # Create frame for album
            album_frame = Frame(self.thumbnail_frame, padx=5, pady=5, width=200, height=220)
            album_frame.grid(row=row, column=col, padx=10, pady=10)
            album_frame.grid_propagate(False)  # Force fixed size
            
            # Album cover
            if cover_path and os.path.exists(cover_path):
                try:
                    img = Image.open(cover_path)
                    img.thumbnail((180, 180))
                    photo = ImageTk.PhotoImage(img)
                    
                    lbl = Label(album_frame, image=photo)
                    lbl.image = photo  # Keep a reference
                    lbl.pack(fill=BOTH, expand=True)
                except:
                    lbl = Label(album_frame, text="No Preview", height=8, width=20, bg="#e0e0e0")
                    lbl.pack(fill=BOTH, expand=True)
            else:
                lbl = Label(album_frame, text="No Preview", height=8, width=20, bg="#e0e0e0")
                lbl.pack(fill=BOTH, expand=True)
            
            # Album name
            Label(album_frame, text=album_name).pack()
            
            # Bind click event
            album_frame.bind("<Button-1>", lambda e, aid=album_id, name=album_name: self.open_album(aid, name))
            
            # Update grid position
            col += 1
            if col >= max_cols:
                col = 0
                row += 1
        
        # Add button to create new album
        create_frame = Frame(self.thumbnail_frame, padx=5, pady=5, width=200, height=220)
        create_frame.grid(row=row if col == 0 else row, column=col, padx=10, pady=10)
        
        btn = Button(create_frame, text="+ New Album", command=self.create_album, height=8, width=20)
        btn.pack(fill=BOTH, expand=True)
    
    def create_album(self):
        """Create a new album"""
        # Create dialog
        dialog = Toplevel(self.root)
        dialog.title("Create New Album")
        dialog.geometry("300x150")
        dialog.resizable(False, False)
        
        # Album name input
        Label(dialog, text="Album Name:").pack(pady=(20, 5))
        name_var = StringVar()
        entry = Entry(dialog, textvariable=name_var, width=30)
        entry.pack(pady=5)
        entry.focus()
        
        def save_album():
            album_name = name_var.get().strip()
            if not album_name:
                messagebox.showerror("Error", "Album name cannot be empty")
                return
                
            date_created = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            self.cursor.execute("""
            INSERT INTO albums (name, date_created)
            VALUES (?, ?)
            """, (album_name, date_created))
            
            self.conn.commit()
            dialog.destroy()
            
            # Refresh albums view
            self.show_albums()
        
        # Buttons
        button_frame = Frame(dialog)
        button_frame.pack(pady=20)
        
        Button(button_frame, text="Cancel", command=dialog.destroy).pack(side=LEFT, padx=10)
        Button(button_frame, text="Create", command=save_album).pack(side=LEFT, padx=10)
    
    def open_album(self, album_id, album_name):
        """Open an album and show its photos"""
        # Clear existing thumbnails
        for widget in self.thumbnail_frame.winfo_children():
            widget.destroy()
        
        # Set title for the current view
        title_frame = Frame(self.thumbnail_frame)
        title_frame.pack(fill=X, pady=10)
        
        Label(title_frame, text=f"Album: {album_name}", font=("Arial", 16)).pack(side=LEFT, padx=20)
        
        # Add buttons for album actions
        Button(title_frame, text="Add Photos", command=lambda: self.add_photos_to_album(album_id)).pack(side=RIGHT, padx=5)
        Button(title_frame, text="Rename", command=lambda: self.rename_album(album_id, album_name)).pack(side=RIGHT, padx=5)
        Button(title_frame, text="Delete Album", command=lambda: self.delete_album(album_id)).pack(side=RIGHT, padx=5)
        Button(title_frame, text="Back to Albums", command=self.show_albums).pack(side=RIGHT, padx=5)
        
        # Get photos in this album
        self.cursor.execute("""
        SELECT p.id, p.path, p.filename FROM photos p
        JOIN album_photos ap ON p.id = ap.photo_id
        WHERE ap.album_id = ?
        ORDER BY p.date_added DESC
        """, (album_id,))
        
        photos = self.cursor.fetchall()
        
        # Create a container for the thumbnails
        thumbnails_container = Frame(self.thumbnail_frame)
        thumbnails_container.pack(fill=BOTH, expand=True, padx=20, pady=10)
        
        if not photos:
            Label(thumbnails_container, text="No photos in this album yet.", font=("Arial", 12)).pack(pady=20)
            return
        
        # Display thumbnails in a grid
        row, col = 0, 0
        max_cols = 4
        
        for img_id, img_path, img_name in photos:
            if os.path.exists(img_path):
                try:
                    # Load and resize image for thumbnail
                    img = Image.open(img_path)
                    img.thumbnail((200, 200))
                    photo = ImageTk.PhotoImage(img)
                    
                    # Create frame for thumbnail
                    thumb_frame = Frame(thumbnails_container, padx=5, pady=5)
                    thumb_frame.grid(row=row, column=col, padx=10, pady=10)
                    
                    # Display thumbnail
                    lbl = Label(thumb_frame, image=photo)
                    lbl.image = photo  # Keep a reference
                    lbl.pack()
                    
                    # Add caption with filename
                    Label(thumb_frame, text=img_name[:20] + "..." if len(img_name) > 20 else img_name).pack()
                    
                    # Bind click event
                    lbl.bind("<Button-1>", lambda e, path=img_path, id=img_id: self.open_image(path, id))
                    
                    # Context menu for removing from album
                    def create_context_menu(photo_id, album_id):
                        menu = Menu(self.root, tearoff=0)
                        menu.add_command(label="Remove from album", 
                                        command=lambda: self.remove_from_album(photo_id, album_id))
                        return menu
                    
                    context_menu = create_context_menu(img_id, album_id)
                    lbl.bind("<Button-3>", lambda e, menu=context_menu: menu.post(e.x_root, e.y_root))
                    
                    # Update grid position
                    col += 1
                    if col >= max_cols:
                        col = 0
                        row += 1
                except Exception as e:
                    print(f"Error loading {img_path}: {e}")
    
    def add_photos_to_album(self, album_id):
        """Add photos to an album"""
        # Create dialog
        dialog = Toplevel(self.root)
        dialog.title("Add Photos to Album")
        dialog.geometry("800x600")
        
        # Get all photos not in this album
        self.cursor.execute("""
        SELECT p.id, p.path, p.filename FROM photos p
        WHERE p.id NOT IN (
            SELECT photo_id FROM album_photos WHERE album_id = ?
        )
        ORDER BY p.date_added DESC
        """, (album_id,))
        
        available_photos = self.cursor.fetchall()
        
        if not available_photos:
            Label(dialog, text="No additional photos available to add.").pack(pady=20)
            return
        
        # Create scrollable frame for thumbnails
        canvas = Canvas(dialog)
        scrollbar = Scrollbar(dialog, orient=VERTICAL, command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        
        scrollbar.pack(side=RIGHT, fill=Y)
        canvas.pack(side=LEFT, fill=BOTH, expand=True)
        
        thumb_frame = Frame(canvas)
        canvas.create_window((0, 0), window=thumb_frame, anchor=NW)
        
        # Variables to track selected photos
        selected_photos = {}
        
        # Display thumbnails in a grid
        row, col = 0, 0
        max_cols = 4
        
        for img_id, img_path, img_name in available_photos:
            if os.path.exists(img_path):
                try:
                    # Load and resize image for thumbnail
                    img = Image.open(img_path)
                    img.thumbnail((150, 150))
                    photo = ImageTk.PhotoImage(img)
                    
                    # Create frame for thumbnail
                    item_frame = Frame(thumb_frame, padx=5, pady=5, bd=1, relief=SOLID)
                    item_frame.grid(row=row, column=col, padx=10, pady=10)
                    
                    # Variable for checkbox
                    var = IntVar()
                    selected_photos[img_id] = var
                    
                    # Display thumbnail
                    lbl = Label(item_frame, image=photo)
                    lbl.image = photo  # Keep a reference
                    lbl.pack()
                    
                    # Add caption with filename
                    Label(item_frame, text=img_name[:15] + "..." if len(img_name) > 15 else img_name).pack()
                    
                    # Add checkbox for selection
                    Checkbutton(item_frame, variable=var).pack()
                    
                    # Update grid position
                    col += 1
                    if col >= max_cols:
                        col = 0
                        row += 1
                except Exception as e:
                    print(f"Error loading {img_path}: {e}")
        
        # Update scroll region
        thumb_frame.update_idletasks()
        canvas.configure(scrollregion=canvas.bbox("all"))
        
        # Add buttons at the bottom
        button_frame = Frame(dialog)
        button_frame.pack(side=BOTTOM, fill=X, pady=10)
        
        def add_selected():
            # Add selected photos to the album
            for photo_id, var in selected_photos.items():
                if var.get() == 1:
                    self.cursor.execute("""
                    INSERT OR IGNORE INTO album_photos (album_id, photo_id)
                    VALUES (?, ?)
                    """, (album_id, photo_id))
            
            self.conn.commit()
            dialog.destroy()
            
            # Refresh album view
            self.cursor.execute("SELECT name FROM albums WHERE id = ?", (album_id,))
            album_name = self.cursor.fetchone()[0]
            self.open_album(album_id, album_name)
        
        Button(button_frame, text="Cancel", command=dialog.destroy).pack(side=RIGHT, padx=10)
        Button(button_frame, text="Add Selected", command=add_selected).pack(side=RIGHT, padx=10)
    
    def remove_from_album(self, photo_id, album_id):
        """Remove a photo from an album"""
        self.cursor.execute("""
        DELETE FROM album_photos 
        WHERE album_id = ? AND photo_id = ?
        """, (album_id, photo_id))
        
        self.conn.commit()
        
        # Refresh album view
        self.cursor.execute("SELECT name FROM albums WHERE id = ?", (album_id,))
        album_name = self.cursor.fetchone()[0]
        self.open_album(album_id, album_name)
    
    def rename_album(self, album_id, current_name):
        """Rename an album"""
        # Create dialog
        dialog = Toplevel(self.root)
        dialog.title("Rename Album")
        dialog.geometry("300x150")
        dialog.resizable(False, False)
        
        # Album name input
        Label(dialog, text="New Album Name:").pack(pady=(20, 5))
        name_var = StringVar(value=current_name)
        entry = Entry(dialog, textvariable=name_var, width=30)
        entry.pack(pady=5)
        entry.focus()
        entry.select_range(0, END)
        
        def save_rename():
            new_name = name_var.get().strip()
            if not new_name:
                messagebox.showerror("Error", "Album name cannot be empty")
                return
                
            self.cursor.execute("""
            UPDATE albums SET name = ? WHERE id = ?
            """, (new_name, album_id))
            
            self.conn.commit()
            dialog.destroy()
            
            # Refresh album view
            self.open_album(album_id, new_name)
        
        # Buttons
        button_frame = Frame(dialog)
        button_frame.pack(pady=20)
        
        Button(button_frame, text="Cancel", command=dialog.destroy).pack(side=LEFT, padx=10)
        Button(button_frame, text="Save", command=save_rename).pack(side=LEFT, padx=10)
    
    def delete_album(self, album_id):
        """Delete an album"""
        if messagebox.askyesno("Confirm Deletion", 
                             "Are you sure you want to delete this album? This won't delete the photos."):
            self.cursor.execute("DELETE FROM album_photos WHERE album_id = ?", (album_id,))
            self.cursor.execute("DELETE FROM albums WHERE id = ?", (album_id,))
            self.conn.commit()
            
            # Go back to albums view
            self.show_albums()
    
    def show_people(self):
        """Show people detected in photos"""
        # Clear existing thumbnails
        for widget in self.thumbnail_frame.winfo_children():
            widget.destroy()
        
        # Set title for the current view
        title_frame = Frame(self.thumbnail_frame)
        title_frame.pack(fill=X, pady=10)
        
        Label(title_frame, text="People", font=("Arial", 16)).pack(side=LEFT, padx=20)
        
        # Get all people
        self.cursor.execute("""
        SELECT id, name, (
            SELECT COUNT(*) FROM photo_people WHERE person_id = people.id
        ) as photo_count
        FROM people
        ORDER BY name
        """)
        
        people = self.cursor.fetchall()
        
        if not people:
            Label(self.thumbnail_frame, text="No people detected in your photos yet.", 
                 font=("Arial", 12)).pack(pady=20)
            return
        
        # Create a container for the people
        people_container = Frame(self.thumbnail_frame)
        people_container.pack(fill=BOTH, expand=True, padx=20, pady=10)
        
        # Display people in a grid
        row, col = 0, 0
        max_cols = 4
        
        for person_id, person_name, photo_count in people:
            # Get a photo of this person
            self.cursor.execute("""
            SELECT p.path FROM photos p
            JOIN photo_people pp ON p.id = pp.photo_id
            WHERE pp.person_id = ?
            ORDER BY p.date_added DESC
            LIMIT 1
            """, (person_id,))
            
            result = self.cursor.fetchone()
            photo_path = result[0] if result else None
            
            # Create frame for person
            person_frame = Frame(people_container, padx=5, pady=5, width=200, height=240)
            person_frame.grid(row=row, column=col, padx=10, pady=10)
            person_frame.grid_propagate(False)  # Force fixed size
            
            # Person photo
            if photo_path and os.path.exists(photo_path):
                try:
                    # Load the image and find faces
                    image = cv2.imread(photo_path)
                    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
                    
                    # Use face detection
                    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
                    faces = face_cascade.detectMultiScale(gray, 1.1, 4)
                    
                    if len(faces) > 0:
                        # Extract the face
                        x, y, w, h = faces[0]
                        face = image[y:y+h, x:x+w]
                        
                        # Convert to PIL Image
                        face_pil = Image.fromarray(cv2.cvtColor(face, cv2.COLOR_BGR2RGB))
                        face_pil.thumbnail((180, 180))
                        photo = ImageTk.PhotoImage(face_pil)
                        
                        lbl = Label(person_frame, image=photo)
                        lbl.image = photo  # Keep a reference
                        lbl.pack(fill=BOTH, expand=True)
                    else:
                        # Just show the image if no face detected
                        img = Image.open(photo_path)
                        img.thumbnail((180, 180))
                        photo = ImageTk.PhotoImage(img)
                        
                        lbl = Label(person_frame, image=photo)
                        lbl.image = photo  # Keep a reference
                        lbl.pack(fill=BOTH, expand=True)
                except:
                    lbl = Label(person_frame, text="No Preview", height=8, width=20, bg="#e0e0e0")
                    lbl.pack(fill=BOTH, expand=True)
            else:
                lbl = Label(person_frame, text="No Preview", height=8, width=20, bg="#e0e0e0")
                lbl.pack(fill=BOTH, expand=True)
            
            # Person name and photo count
            Label(person_frame, text=person_name).pack()
            Label(person_frame, text=f"{photo_count} photos").pack()
            
            # Bind click event
            person_frame.bind("<Button-1>", lambda e, pid=person_id, name=person_name: 
                           self.open_person(pid, name))
            
            # Update grid position
            col += 1
            if col >= max_cols:
                col = 0
                row += 1
    
    def open_person(self, person_id, person_name):
        """Show all photos with a specific person"""
        # Clear existing thumbnails
        for widget in self.thumbnail_frame.winfo_children():
            widget.destroy()
        
        # Set title for the current view
        title_frame = Frame(self.thumbnail_frame)
        title_frame.pack(fill=X, pady=10)
        
        Label(title_frame, text=f"Person: {person_name}", font=("Arial", 16)).pack(side=LEFT, padx=20)
        
        # Add buttons for person actions
        Button(title_frame, text="Rename", command=lambda: self.rename_person(person_id, person_name)).pack(side=RIGHT, padx=5)
        Button(title_frame, text="Back to People", command=self.show_people).pack(side=RIGHT, padx=5)
        
        # Get photos with this person
        self.cursor.execute("""
        SELECT p.id, p.path, p.filename FROM photos p
        JOIN photo_people pp ON p.id = pp.photo_id
        WHERE pp.person_id = ?
        ORDER BY p.date_added DESC
        """, (person_id,))
        
        photos = self.cursor.fetchall()
        
        # Create a container for the thumbnails
        thumbnails_container = Frame(self.thumbnail_frame)
        thumbnails_container.pack(fill=BOTH, expand=True, padx=20, pady=10)
        
        if not photos:
            Label(thumbnails_container, text="No photos found with this person.", 
                 font=("Arial", 12)).pack(pady=20)
            return
        
        # Display thumbnails in a grid
        row, col = 0, 0
        max_cols = 4
        
        for img_id, img_path, img_name in photos:
            if os.path.exists(img_path):
                try:
                    # Load and resize image for thumbnail
                    img = Image.open(img_path)
                    img.thumbnail((200, 200))
                    photo = ImageTk.PhotoImage(img)
                    
                    # Create frame for thumbnail
                    thumb_frame = Frame(thumbnails_container, padx=5, pady=5)
                    thumb_frame.grid(row=row, column=col, padx=10, pady=10)
                    
                    # Display thumbnail
                    lbl = Label(thumb_frame, image=photo)
                    lbl.image = photo  # Keep a reference
                    lbl.pack()
                    
                    # Add caption with filename
                    Label(thumb_frame, text=img_name[:20] + "..." if len(img_name) > 20 else img_name).pack()
                    
                    # Bind click event
                    lbl.bind("<Button-1>", lambda e, path=img_path, id=img_id: self.open_image(path, id))
                    
                    # Update grid position
                    col += 1
                    if col >= max_cols:
                        col = 0
                        row += 1
                except Exception as e:
                    print(f"Error loading {img_path}: {e}")
    
    def rename_person(self, person_id, current_name):
        """Rename a person"""
        # Create dialog
        dialog = Toplevel(self.root)
        dialog.title("Rename Person")
        dialog.geometry("300x150")
        dialog.resizable(False, False)
        
        # Person name input
        Label(dialog, text="Person Name:").pack(pady=(20, 5))
        name_var = StringVar(value=current_name)
        entry = Entry(dialog, textvariable=name_var, width=30)
        entry.pack(pady=5)
        entry.focus()
        entry.select_range(0, END)
        
        def save_rename():
            new_name = name_var.get().strip()
            if not new_name:
                messagebox.showerror("Error", "Name cannot be empty")
                return
                
            self.cursor.execute("""
            UPDATE people SET name = ? WHERE id = ?
            """, (new_name, person_id))
            
            self.conn.commit()
            dialog.destroy()
            
            # Refresh person view
            self.open_person(person_id, new_name)
        
        # Buttons
        button_frame = Frame(dialog)
        button_frame.pack(pady=20)
        
        Button(button_frame, text="Cancel", command=dialog.destroy).pack(side=LEFT, padx=10)
        Button(button_frame, text="Save", command=save_rename).pack(side=LEFT, padx=10)
    
    def search_photos(self, event=None):
        """Search photos based on filenames, metadata, etc."""
        search_term = self.search_var.get().strip()
        if not search_term:
            self.show_all_photos()
            return
        
        # Search in filenames, people names, and metadata
        self.cursor.execute("""
        SELECT DISTINCT p.id, p.path, p.filename FROM photos p
        LEFT JOIN photo_people pp ON p.id = pp.photo_id
        LEFT JOIN people pe ON pp.person_id = pe.id
        WHERE 
            p.filename LIKE ? OR
            pe.name LIKE ? OR
            p.metadata LIKE ?
        ORDER BY p.date_added DESC
        """, (f"%{search_term}%", f"%{search_term}%", f"%{search_term}%"))
        
        self.image_library = self.cursor.fetchall()
        
        # Display results
        self.display_thumbnails()


def main():
    root = Tk()
    app = PythonPhotosApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()