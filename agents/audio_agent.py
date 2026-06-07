import asyncio
import os
import requests
from pathlib import Path
from typing import Dict, Any
try:
    from moviepy.editor import AudioFileClip
except ImportError:
    from moviepy.audio.io.AudioFileClip import AudioFileClip
import config.settings as settings

class AudioAgent:
    def __init__(self):
        pass

    def generate_voiceover(self, text: str, voice_name: str = None, provider: str = None, output_path: Path = None) -> Dict[str, Any]:
        """
        Generate a voice narration file from text.
        Returns a dictionary containing 'audio_path' and 'duration'.
        """
        if not provider:
            provider = settings.DEFAULT_TTS_PROVIDER
        if not voice_name:
            voice_name = settings.DEFAULT_VOICE_NAME
        if not output_path:
            output_path = settings.OUTPUT_DIR / f"tts_{hash(text) & 0xffffffff}.mp3"

        audio_file = None
        
        # ElevenLabs execution
        if provider == "elevenlabs" and settings.ELEVENLABS_API_KEY:
            try:
                print(f"Generating ElevenLabs voiceover using voice: {voice_name}")
                audio_file = self._call_elevenlabs(text, voice_name, output_path)
            except Exception as e:
                print(f"ElevenLabs TTS failed: {e}. Falling back to Microsoft Edge TTS.")
                provider = "edge"
        
        # Microsoft Edge TTS execution (fallback or primary)
        if not audio_file or provider == "edge":
            try:
                print(f"Generating Edge TTS voiceover using voice: {voice_name}")
                # Translate voice names to Edge TTS formatting if needed
                edge_voice = self._map_to_edge_voice(voice_name)
                audio_file = self._call_edge_tts(text, edge_voice, output_path)
            except Exception as e:
                print(f"Edge TTS failed: {e}. Attempting basic gTTS backup.")
                try:
                    audio_file = self._call_gtts(text, output_path)
                except Exception as ge:
                    raise RuntimeError(f"All TTS generation methods failed. gTTS error: {ge}")

        # Measure audio duration using MoviePy AudioFileClip
        duration = 0.0
        if audio_file and Path(audio_file).exists():
            try:
                audio_clip = AudioFileClip(str(audio_file))
                duration = audio_clip.duration
                audio_clip.close()
            except Exception as e:
                print(f"Error measuring audio duration: {e}. Using fallback estimate.")
                # Fallback estimate: ~130-150 words per minute (about 2.2 words per second)
                words = len(text.split())
                duration = max(2.5, words / 2.2)

        return {
            "audio_path": str(audio_file),
            "duration": duration
        }

    def _call_elevenlabs(self, text: str, voice_id: str, output_path: Path) -> Path:
        # ElevenLabs API voice ID is required. Defaults to '21m00Tcm4TlvDq8ikWAM' (Rachel) if voice_id is standard name
        eleven_voice = voice_id if len(voice_id) > 10 else "21m00Tcm4TlvDq8ikWAM"
        
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{eleven_voice}"
        headers = {
            "Accept": "audio/mpeg",
            "Content-Type": "application/json",
            "xi-api-key": settings.ELEVENLABS_API_KEY
        }
        data = {
            "text": text,
            "model_id": "eleven_monolingual_v1",
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.5
            }
        }
        
        response = requests.post(url, json=data, headers=headers)
        if response.status_code == 200:
            with open(output_path, "wb") as f:
                f.write(response.content)
            return output_path
        else:
            raise RuntimeError(f"ElevenLabs API error: {response.status_code} - {response.text}")

    def _call_edge_tts(self, text: str, voice: str, output_path: Path) -> Path:
        import edge_tts
        
        async def generate():
            communicate = edge_tts.Communicate(text, voice)
            await communicate.save(str(output_path))
            
        # Run inside standard event loop, handling cases if loop is already running (e.g. in Streamlit)
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
        if loop.is_running():
            # Use nest_asyncio or run_coroutine_threadsafe if already running
            # In Streamlit, running in executor is safest
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, generate())
                future.result()
        else:
            loop.run_until_complete(generate())
            
        return output_path

    def _call_gtts(self, text: str, output_path: Path) -> Path:
        from gtts import gTTS
        tts = gTTS(text=text, lang="en")
        tts.save(str(output_path))
        return output_path

    def _map_to_edge_voice(self, voice_name: str) -> str:
        """Helper to map user selections to edge-tts neural voices."""
        voice_map = {
            "male": "en-US-GuyNeural",
            "female": "en-US-AriaNeural",
            "british": "en-GB-SoniaNeural",
            "spanish": "es-ES-AlvaroNeural",
            "spanish_mex": "es-MX-DaliaNeural",
            "french": "fr-FR-HenriNeural",
            "german": "de-DE-ConradNeural",
            "hindi": "hi-IN-MadhurNeural"
        }
        normalized = voice_name.lower().strip()
        if normalized in voice_map:
            return voice_map[normalized]
            
        # Return default if not found, or assume the user passed a direct neural voice name (e.g., en-US-AriaNeural)
        return voice_name
