# AI Video Agent

An AI-powered multi-agent video generation platform built in Python. This application allows users to enter a prompt, select from three distinct styling modes, customize voice narration, aspect ratios, and ambient background music, and compile fully synchronized educational videos automatically.

---

## Key Features

- **Multi-Agent Architecture**: Separate specialized AI agents handle scripts, TTS audio, visuals, SRT subtitles, canvas rendering, and final video assembly.
- **Three Styling Modes**:
  1. **Standard AI Video**: Educational typography slides, rich gradients, synced narrator voice, and modern overlays. (Supports OpenAI DALL-E image generation).
  2. **Whiteboard Video**: Simulates classroom notebook sketches with dynamic character-by-character handwriting effects and active hand-eraser overlays moving across the screen.
  3. **Animated Video**: Motion graphics engine that renders animated circles, rectangles, lines, and connectors showing processes, labeled nodes, and smooth zoom translations.
- **Dynamic Streamlit Front-End**: Interactive controls to load keys, preview live system logs, track active progress status, play clips in-app, download final results, and browse previous creations.
- **Zero-Dependency Subtitle Burning**: Custom frame-filter burning written completely in pure Python. Eliminates system ImageMagick configurations.
- **No-Key Fallbacks**:
  - Uses Google Gemini, OpenAI, or Groq for scriptwriter models (falls back to a rule-based offline template generator).
  - Uses ElevenLabs for voices (falls back to Microsoft Edge-TTS neural voices for free, realistic multilingual pronunciations).
  - Uses DALL-E for visual artwork (falls back to an elegant slate card/gradient typography slide designer).

---

## Folder Structure

```
video-agent/
│
├── config/
│   └── settings.py          # Environment, fallback paths, and directory management
│
├── agents/
│   ├── script_agent.py      # Educational scriptwriter (Gemini/OpenAI/Groq/Offline Mock)
│   ├── image_agent.py       # Graphic visualizer (DALL-E/Stability/Slate Cards)
│   ├── audio_agent.py       # Speech synthesizer (ElevenLabs/Edge TTS/gTTS)
│   ├── subtitle_agent.py    # Time-aligned SRT builder and segmenter
│   ├── whiteboard_agent.py  # Whiteboard handwriting simulator (OpenCV/Pillow)
│   ├── animation_agent.py   # Motion diagram animator (OpenCV/Pillow)
│   ├── video_agent.py       # Video assembler, crossfades, background music, aspect ratios
│   └── orchestrator_agent.py# System coordinator & execution log streamer
│
├── assets/                  # Default vector drawing assets (hand, eraser, background)
├── output/                  # Final video files & compilation histories
├── utils/
│   ├── asset_generator.py   # Programmatic default asset generator (hand, eraser)
│   └── cache.py             # Script caching module
│
├── app.py                   # Streamlit web dashboard UI
├── main.py                  # Standalone CLI entrypoint
├── requirements.txt         # Package requirements
└── env.example              # Configuration environment template
```

---

## Setup & Installation

### 1. Prerequisites
- **Python 3.9+**
- **FFmpeg**: MoviePy requires FFmpeg. It is typically downloaded automatically by imageio on first execution. If you encounter issues on Windows, download FFmpeg, extract it, and add the `/bin` directory to your system path.

### 2. Configure Environment
1. Clone or open the workspace.
2. Copy `env.example` to `.env`:
   ```bash
   copy env.example .env
   ```
3. Open `.env` and fill in your API credentials (optional, fallbacks will trigger if empty):
   - `GEMINI_API_KEY`: Google Gemini api key.
   - `OPENAI_API_KEY`: OpenAI API credentials.
   - `GROQ_API_KEY`: Groq Llama-3 compiler.
   - `ELEVENLABS_API_KEY`: Premium voices.

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

---

## Usage

### Run via Web Dashboard (Streamlit)
To start the interactive frontend, run:
```bash
streamlit run app.py
```
Open the browser at `http://localhost:8501`. Enter your prompt, configure your parameters in the sidebar, select a style, and generate!

### Run via Command-Line Interface (CLI)
You can run automated generations using `main.py`.

**Run standard mode:**
```bash
python main.py --prompt "Explain photosynthesis" --mode standard
```

**Run whiteboard mode:**
```bash
python main.py --prompt "How databases scale" --mode whiteboard
```

**Run animated mode:**
```bash
python main.py --prompt "Explain nuclear fusion" --mode animated
```

**Offline Dry-Run (Mock Mode):**
To test the pipeline flow and video compilation without consuming API credits, use the `--mock` flag:
```bash
python main.py --prompt "Test prompt" --mode whiteboard --mock
```
This bypasses internet requirements for LLM and image generation, completing video exports in seconds.
