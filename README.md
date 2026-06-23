# AI Video Reel Maker

An automated tool to generate short-form video content (Reels, TikToks, Shorts) from a folder of images and text.

## Features
- **Auto Text Segmentation**: Splits long text into sentences/chunks.
- **Dynamic Effects**: Applies Ken Burns (Pan & Zoom) to static images.
- **Professional Overlays**: Adds semi-transparent text boxes for high readability.
- **Transitions**: Smooth crossfades between scenes.
- **Audio Support**: Background music mixing.
- **AI Narration**: Integrated gTTS (Google Text-to-Speech).
- **Multiple Aspect Ratios**: 9:16 (Vertical), 16:9 (Landscape), 1:1 (Square).
- **GUI & CLI**: Use the terminal or a windowed interface.

## Installation

1. Clone or download this repository.
2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
   *Note: If you want high-quality text rendering via MoviePy, please install [ImageMagick](https://imagemagick.org/script/download.php).*

## How to Use

### CLI (Command Line Interface)
Run the script directly from your terminal:
```bash
python reel_maker.py --images ./my_photos --text "Your story here..." --output reel.mp4 --ratio 9:16 --tts
```

**Arguments:**
- `--images`: Path to folder with .jpg/.png files.
- `--text`: The text content for the video.
- `--text_file`: (Optional) Path to a .txt file instead of raw text.
- `--output`: Name of the result file (default: `output_reel.mp4`).
- `--ratio`: `9:16`, `16:9`, or `1:1`.
- `--music`: (Optional) Path to an MP3 for background music.
- `--tts`: Flag to enable text-to-speech.

### GUI (Graphical User Interface)
If you prefer a visual interface:
```bash
python gui_maker.py
```

## Dependencies
- `moviepy`: Video editing.
- `Pillow`: Image processing.
- `nltk`: Natural Language Toolkit for sentence splitting.
- `gTTS`: Google Text-to-Speech.
- `pygame`: (Optional) for moviepy previewing/audio handling.
