import os
import argparse
import random
from PIL import Image, ImageDraw, ImageFont
import nltk
from gtts import gTTS
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips, CompositeVideoClip, TextClip, ColorClip, vfx
from moviepy.video.fx.all import resize

# Ensure NLTK data is downloaded
import ssl
try:
    _create_unverified_https_context = ssl._create_unverified_context
except AttributeError:
    pass
else:
    ssl._create_default_https_context = _create_unverified_https_context

try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')

class VideoGenerator:
    def __init__(self, images_path, text, output_path="output_reel.mp4", resolution=(1080, 1920), music_path=None, use_tts=False):
        self.images_path = images_path
        self.text = text
        self.output_path = output_path
        self.resolution = resolution  # (width, height)
        self.music_path = music_path
        self.use_tts = use_tts
        self.fps = 24
        self.image_files = self.load_images()
        self.chunks = self.split_text()

    def load_images(self):
        extensions = ('.jpg', '.jpeg', '.png')
        files = [os.path.join(self.images_path, f) for f in os.listdir(self.images_path) if f.lower().endswith(extensions)]
        if not files:
            raise ValueError(f"No images found in {self.images_path}")
        return files

    def split_text(self):
        # Split text into sentences using NLTK
        sentences = nltk.sent_tokenize(self.text)
        return sentences

    def create_text_image(self, text, duration):
        """Creates an image clip with text overlay using Pillow for better control/readability."""
        w, h = self.resolution
        # Create a transparent overlay
        img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        
        # Load a font (fallback to default if necessary)
        try:
            # Try to find a common font on Windows
            font = ImageFont.truetype("arial.ttf", 60)
        except:
            font = ImageFont.load_default()

        # Calculate text size and position
        # We want it in the middle-bottom area
        max_width = int(w * 0.8)
        lines = []
        words = text.split()
        current_line = []
        for word in words:
            test_line = " ".join(current_line + [word])
            # Check size using font.getbbox (newer PIL) or font.getsize (older PIL)
            try:
                bbox = draw.textbbox((0, 0), test_line, font=font)
                line_width = bbox[2] - bbox[0]
            except AttributeError:
                line_width, _ = draw.textsize(test_line, font=font)

            if line_width <= max_width:
                current_line.append(word)
            else:
                lines.append(" ".join(current_line))
                current_line = [word]
        lines.append(" ".join(current_line))
        
        full_text = "\n".join(lines)
        
        # Draw background box for readability
        try:
            bbox = draw.multiline_textbbox((0, 0), full_text, font=font, align="center")
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        except AttributeError:
            tw, th = draw.multiline_textsize(full_text, font=font)

        padding = 20
        rect_x0 = (w - tw) / 2 - padding
        rect_y0 = h * 0.7 - padding
        rect_x1 = (w + tw) / 2 + padding
        rect_y1 = h * 0.7 + th + padding
        
        draw.rectangle([rect_x0, rect_y0, rect_x1, rect_y1], fill=(0, 0, 0, 160))
        draw.multiline_text((w / 2, h * 0.7), full_text, font=font, fill="white", anchor="mt", align="center")
        
        # Convert PIL to MoviePy ImageClip
        return ImageClip(os.path.abspath("temp_text.png")).set_duration(duration) # This is a bit hacky, better to use temp file

    def apply_ken_burns(self, clip, duration):
        """Applies a subtle zoom effect."""
        # Randomly choose between zoom-in and zoom-out
        zoom_ratio = 0.1 # 10% zoom
        if random.random() > 0.5:
            # Zoom in
            return clip.fx(vfx.resize, lambda t: 1 + zoom_ratio * (t / duration))
        else:
            # Zoom out
            return clip.fx(vfx.resize, lambda t: 1 + zoom_ratio * (1 - t / duration))

    def create_clips(self):
        clips = []
        num_chunks = len(self.chunks)
        num_images = len(self.image_files)
        
        # Duration per chunk (default 3-5 seconds depending on length)
        # Or if we use TTS, we'll need to match audio duration
        
        temp_files = []
        
        for i, chunk in enumerate(self.chunks):
            image_file = self.image_files[i % num_images]
            
            # 1. Handle TTS if enabled
            audio_duration = 3.0 # Default
            audio_clip = None
            if self.use_tts:
                tts = gTTS(text=chunk, lang='en')
                temp_audio = f"temp_audio_{i}.mp3"
                tts.save(temp_audio)
                temp_files.append(temp_audio)
                audio_clip = AudioFileClip(temp_audio)
                audio_duration = audio_clip.duration + 0.5 # Add a small buffer
            
            # 2. Create Image Clip
            img_clip = ImageClip(image_file).set_duration(audio_duration)
            # Resize image to cover resolution (crop/fill)
            w, h = self.resolution
            img_clip = img_clip.resize(height=h) if img_clip.w/img_clip.h < w/h else img_clip.resize(width=w)
            img_clip = img_clip.set_position('center')
            
            # Apply Ken Burns
            img_clip = self.apply_ken_burns(img_clip, audio_duration)
            
            # 3. Add Text Overlay
            # We'll use TextClip if ImageMagick is available, else PIL
            # For this script, I'll use a helper to render text onto a transparent image then composite
            text_overlay = self.get_text_clip(chunk, audio_duration)
            
            # 4. Final Clip for this chunk
            chunk_clip = CompositeVideoClip([img_clip, text_overlay], size=self.resolution)
            if audio_clip:
                chunk_clip = chunk_clip.set_audio(audio_clip)
            
            clips.append(chunk_clip)
            
        return clips, temp_files

    def get_text_clip(self, text, duration):
        """Attempts to use MoviePy TextClip, falls back to Pillow if it fails."""
        try:
            # TextClip requires ImageMagick. This is the preferred way if available.
            t_clip = TextClip(
                text,
                fontsize=70,
                color='white',
                font='Arial-Bold',
                stroke_color='black',
                stroke_width=2,
                method='caption',
                align='center',
                size=(self.resolution[0] * 0.8, None)
            ).set_duration(duration).set_position(('center', self.resolution[1] * 0.7))
            return t_clip
        except Exception as e:
            print(f"MoviePy TextClip (ImageMagick) not found or failed. Falling back to PIL. Error: {e}")
            return self.create_pil_text_clip(text, duration)

    def create_pil_text_clip(self, text, duration):
        """Creates an image clip with text overlay using Pillow."""
        w, h = self.resolution
        # Create a transparent overlay
        img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        
        # Load a font
        try:
            font = ImageFont.truetype("arial.ttf", 60)
        except:
            font = ImageFont.load_default()

        # Wrap text
        max_width = int(w * 0.8)
        lines = []
        words = text.split()
        current_line = []
        for word in words:
            test_line = " ".join(current_line + [word])
            try:
                bbox = draw.textbbox((0, 0), test_line, font=font)
                line_width = bbox[2] - bbox[0]
            except AttributeError:
                line_width, _ = draw.textsize(test_line, font=font)

            if line_width <= max_width:
                current_line.append(word)
            else:
                lines.append(" ".join(current_line))
                current_line = [word]
        lines.append(" ".join(current_line))
        full_text = "\n".join(lines)
        
        # Calculate background box size
        try:
            bbox = draw.multiline_textbbox((0, 0), full_text, font=font, align="center")
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        except AttributeError:
            tw, th = draw.multiline_textsize(full_text, font=font)

        padding = 20
        rect_x0 = (w - tw) / 2 - padding
        rect_y0 = h * 0.7 - padding
        rect_x1 = (w + tw) / 2 + padding
        rect_y1 = h * 0.7 + th + padding
        
        # Draw background and text
        draw.rectangle([rect_x0, rect_y0, rect_x1, rect_y1], fill=(0, 0, 0, 160))
        draw.multiline_text((w / 2, h * 0.7), full_text, font=font, fill="white", anchor="mt", align="center")
        
        # Save temp image and load as ImageClip
        temp_img_path = f"temp_text_{random.randint(0, 10000)}.png"
        img.save(temp_img_path)
        clip = ImageClip(temp_img_path).set_duration(duration)
        
        # We can't delete the file immediately because ImageClip reads it later or lazily
        # So we'll add it to a list for later cleanup if we had one, or just leave it.
        # For simplicity in this script, we'll try to cleanup after render.
        if not hasattr(self, '_temp_images'):
            self._temp_images = []
        self._temp_images.append(temp_img_path)
        
        return clip

    def render(self):
        print(f"Generating video with {len(self.chunks)} chunks...")
        self._temp_images = []
        clips, temp_files = self.create_clips()
        
        # Apply transitions (crossfade)
        final_video = concatenate_videoclips(clips, method="compose", padding=-0.5) # -0.5 padding for half-second crossfade
        
        # Add background music if provided
        if self.music_path:
            bg_music = AudioFileClip(self.music_path).volumex(0.2) # Lower volume
            # Loop music if shorter than video
            if bg_music.duration < final_video.duration:
                bg_music = bg_music.fx(vfx.loop, duration=final_video.duration)
            else:
                bg_music = bg_music.subclip(0, final_video.duration)
            
            # Mix with TTS audio if present
            if final_video.audio:
                from moviepy.audio.AudioClip import CompositeAudioClip
                new_audio = CompositeAudioClip([final_video.audio, bg_music])
                final_video = final_video.set_audio(new_audio)
            else:
                final_video = final_video.set_audio(bg_music)
        
        final_video.write_videofile(self.output_path, fps=self.fps, codec="libx264", audio_codec="aac")
        
        # Cleanup temp files
        all_temp = temp_files + getattr(self, '_temp_images', [])
        for f in all_temp:
            try:
                if os.path.exists(f):
                    os.remove(f)
            except Exception as e:
                print(f"Cleanup failed for {f}: {e}")
        print(f"Video saved to {self.output_path}")

def main():
    parser = argparse.ArgumentParser(description="AI Short-form Video Generator")
    parser.add_argument("--images", required=True, help="Path to images folder")
    parser.add_argument("--text", help="Story text")
    parser.add_argument("--text_file", help="Path to text file")
    parser.add_argument("--output", default="output_reel.mp4", help="Output filename")
    parser.add_argument("--ratio", default="9:16", choices=["9:16", "16:9", "1:1"], help="Aspect ratio")
    parser.add_argument("--music", help="Path to background music file")
    parser.add_argument("--tts", action="store_true", help="Enable Text-to-Speech")
    
    args = parser.parse_args()
    
    # Handle text input
    text = args.text
    if args.text_file:
        with open(args.text_file, 'r', encoding='utf-8') as f:
            text = f.read()
    
    if not text:
        print("Error: No text provided.")
        return

    # Define resolution
    ratios = {
        "9:16": (1080, 1920),
        "16:9": (1920, 1080),
        "1:1": (1080, 1080)
    }
    res = ratios[args.ratio]
    
    generator = VideoGenerator(
        images_path=args.images,
        text=text,
        output_path=args.output,
        resolution=res,
        music_path=args.music,
        use_tts=args.tts
    )
    generator.render()

if __name__ == "__main__":
    main()
