import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import threading
import os
from reel_maker import VideoGenerator

class VideoMakerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("AI Reel Maker")
        self.root.geometry("600x500")
        
        self.images_path = tk.StringVar()
        self.music_path = tk.StringVar()
        self.output_path = tk.StringVar(value="output_reel.mp4")
        self.ratio = tk.StringVar(value="9:16")
        self.use_tts = tk.BooleanVar(value=True)

        self.create_widgets()

    def create_widgets(self):
        padding = {'padx': 10, 'pady': 5}
        
        # Images Folder
        tk.Label(self.root, text="Images Folder:").pack(anchor='w', **padding)
        frame_img = tk.Frame(self.root)
        frame_img.pack(fill='x', **padding)
        tk.Entry(frame_img, textvariable=self.images_path).pack(side='left', fill='x', expand=True)
        tk.Button(frame_img, text="Browse", command=self.browse_images).pack(side='right')

        # Text Input
        tk.Label(self.root, text="Story/Script Text:").pack(anchor='w', **padding)
        self.text_area = tk.Text(self.root, height=8)
        self.text_area.pack(fill='both', **padding)

        # Settings
        frame_settings = tk.LabelFrame(self.root, text="Settings")
        frame_settings.pack(fill='x', **padding)
        
        tk.Label(frame_settings, text="Aspect Ratio:").grid(row=0, column=0, sticky='w', **padding)
        ttk.Combobox(frame_settings, textvariable=self.ratio, values=["9:16", "16:9", "1:1"]).grid(row=0, column=1, sticky='w', **padding)
        
        tk.Checkbutton(frame_settings, text="Enable TTS", variable=self.use_tts).grid(row=0, column=2, sticky='w', **padding)
        
        tk.Label(frame_settings, text="Background Music (Optional):").grid(row=1, column=0, sticky='w', **padding)
        tk.Entry(frame_settings, textvariable=self.music_path).grid(row=1, column=1, sticky='ew', **padding)
        tk.Button(frame_settings, text="Browse", command=self.browse_music).grid(row=1, column=2, sticky='w', **padding)

        # Output Name
        tk.Label(self.root, text="Output Filename (e.g. reel.mp4):").pack(anchor='w', **padding)
        tk.Entry(self.root, textvariable=self.output_path).pack(fill='x', **padding)

        # Render Button
        self.render_btn = tk.Button(self.root, text="Render Video", command=self.start_render, bg='green', fg='white', font=('Arial', 12, 'bold'))
        self.render_btn.pack(pady=20)
        
        self.progress = ttk.Progressbar(self.root, mode='indeterminate')
        self.progress.pack(fill='x', **padding)

    def browse_images(self):
        path = filedialog.askdirectory()
        if path:
            self.images_path.set(path)

    def browse_music(self):
        path = filedialog.askopenfilename(filetypes=[("Audio Files", "*.mp3 *.wav")])
        if path:
            self.music_path.set(path)

    def start_render(self):
        text = self.text_area.get("1.0", tk.END).strip()
        if not self.images_path.get() or not text:
            messagebox.showerror("Error", "Please provide images folder and text content.")
            return
        
        self.render_btn.config(state='disabled')
        self.progress.start()
        
        # Run in thread to not freeze GUI
        thread = threading.Thread(target=self.run_generator, args=(text,))
        thread.start()

    def run_generator(self, text):
        ratios = {
            "9:16": (1080, 1920),
            "16:9": (1920, 1080),
            "1:1": (1080, 1080)
        }
        res = ratios[self.ratio.get()]
        
        try:
            generator = VideoGenerator(
                images_path=self.images_path.get(),
                text=text,
                output_path=self.output_path.get(),
                resolution=res,
                music_path=self.music_path.get() if self.music_path.get() else None,
                use_tts=self.use_tts.get()
            )
            generator.render()
            messagebox.showinfo("Success", f"Video rendered successfully to {self.output_path.get()}")
        except Exception as e:
            messagebox.showerror("Error", f"An error occurred: {str(e)}")
        finally:
            self.progress.stop()
            self.render_btn.config(state='normal')

if __name__ == "__main__":
    root = tk.Tk()
    app = VideoMakerGUI(root)
    root.mainloop()
