"""Text-to-Speech engine using Gemini Live speech with fallback options."""

import asyncio
import logging
import os
import subprocess
import threading
import wave
from pathlib import Path

from app.config import config

logger = logging.getLogger(__name__)


class TTSEngine:
    """Text-to-Speech engine with Gemini primary and fallback options."""
    
    def __init__(self) -> None:
        self.gemini_client = None
        self._init_gemini()

    def _init_gemini(self) -> None:
        try:
            from google import genai
            if config.gemini_api_key:
                self.gemini_client = genai.Client(api_key=config.gemini_api_key)
        except Exception as e:
            logger.warning(f"Gemini TTS not available: {e}")
    
    def synthesize(
        self,
        text: str,
        output_path: str | Path,
        voice: str = "en-US-Neural2-A",  # Default voice
        speed: float = 1.0,
    ) -> bool:
        """
        Synthesize text to speech.
        
        Args:
            text: Text to synthesize
            output_path: Output .wav file path
            voice: Voice identifier
            speed: Speech speed multiplier
            
        Returns:
            True if successful
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        if self.gemini_client:
            if self._synthesize_gemini(text, output_path, voice, speed):
                return True

        # Fallback to gTTS
        if self._synthesize_gtts(text, output_path):
            return True
        
        # Fallback to system TTS (macOS say, Windows SAPI, Linux espeak)
        if self._synthesize_system(text, output_path):
            return True
        
        logger.error("All TTS engines failed")
        return False
    
    def _live_voice_name(self, voice: str) -> str:
        live_voices = {
            "puck", "charon", "kore", "fenrir", "aoede", "leda", "orus", "zephyr",
        }
        if voice and voice.lower() in live_voices:
            return voice.capitalize() if voice.lower() != "aoede" else "Aoede"
        return "Kore"

    def _write_pcm_wav(self, output_path: Path, pcm: bytes, sample_rate: int = 24000) -> None:
        with wave.open(str(output_path), "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(pcm)

    def _run_async(self, factory):
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(factory())

        result = []
        error = []

        def runner():
            try:
                result.append(asyncio.run(factory()))
            except Exception as exc:
                error.append(exc)

        thread = threading.Thread(target=runner, daemon=True)
        thread.start()
        thread.join()
        if error:
            raise error[0]
        return result[0] if result else b""

    def _synthesize_gemini(
        self,
        text: str,
        output_path: Path,
        voice: str,
        speed: float,
    ) -> bool:
        """Synthesize using Gemini TTS."""
        try:
            from google.genai import types

            response = self.gemini_client.models.generate_content(
                model=config.gemini_model_speech,
                contents=text,
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(
                                voice_name=self._live_voice_name(voice),
                            )
                        )
                    ),
                ),
            )
            if not (response.candidates and response.candidates[0].content.parts):
                return False
            part = response.candidates[0].content.parts[0]
            audio_data = part.inline_data.data
            mime = getattr(part.inline_data, "mime_type", "") or ""
            if "wav" in mime or audio_data[:4] == b"RIFF":
                output_path.write_bytes(audio_data)
            else:
                self._write_pcm_wav(output_path, audio_data)
            logger.info(f"Gemini TTS synthesized: {output_path}")
            return True
        except Exception as e:
            logger.warning(f"Gemini TTS failed: {e}")
            try:
                audio = self._run_async(lambda: self._synthesize_gemini_live(text, voice))
                if audio:
                    self._write_pcm_wav(output_path, audio)
                    logger.info(f"Gemini Live speech synthesized: {output_path}")
                    return True
            except Exception as live_error:
                logger.warning(f"Gemini Live speech failed: {live_error}")
        return False

    async def _synthesize_gemini_live(self, text: str, voice: str) -> bytes:
        from google.genai import types

        live_config = types.LiveConnectConfig(
            response_modalities=["AUDIO"],
            thinking_config=types.ThinkingConfig(thinking_level="low"),
            system_instruction=(
                "You are a voiceover narrator. Read the user's script aloud verbatim. "
                "Do not add extra words, greetings, or commentary."
            ),
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name=self._live_voice_name(voice),
                    )
                )
            ),
        )
        chunks: list[bytes] = []
        async with self.gemini_client.aio.live.connect(
            model=config.gemini_model_speech,
            config=live_config,
        ) as session:
            await session.send_client_content(
                turns=types.Content(role="user", parts=[types.Part(text=text)]),
                turn_complete=True,
            )
            async for message in session.receive():
                status = getattr(message, "interaction_status", None)
                if message.data:
                    chunks.append(message.data)
                server_content = getattr(message, "server_content", None)
                if server_content and getattr(server_content, "model_turn", None):
                    for part in server_content.model_turn.parts or []:
                        inline = getattr(part, "inline_data", None)
                        if inline and getattr(inline, "data", None):
                            chunks.append(inline.data)
                if status == "IDLE":
                    break
                if server_content and getattr(server_content, "turn_complete", False) and status != "IN_PROGRESS":
                    break
        return b"".join(chunks)
    
    def _synthesize_gtts(self, text: str, output_path: Path) -> bool:
        """Synthesize using gTTS (Google Text-to-Speech)."""
        try:
            from gtts import gTTS
            
            tts = gTTS(text=text, lang='en', slow=False)
            tts.save(str(output_path))
            logger.info(f"gTTS synthesized: {output_path}")
            return True
            
        except Exception as e:
            logger.warning(f"gTTS failed: {e}")
        
        return False
    
    def _synthesize_system(self, text: str, output_path: Path) -> bool:
        """Synthesize using system TTS command."""
        system = os.name
        
        try:
            if system == "posix":
                # macOS
                if subprocess.run(["which", "say"], capture_output=True).returncode == 0:
                    subprocess.run([
                        "say", "-v", "Samantha", "-o", str(output_path.with_suffix(".aiff")), text
                    ], check=True)
                    # Convert aiff to wav
                    subprocess.run([
                        "ffmpeg", "-y", "-i", str(output_path.with_suffix(".aiff")),
                        "-ar", "22050", str(output_path)
                    ], check=True, capture_output=True)
                    output_path.with_suffix(".aiff").unlink(missing_ok=True)
                    logger.info(f"macOS say synthesized: {output_path}")
                    return True
                
                # Linux - espeak
                if subprocess.run(["which", "espeak"], capture_output=True).returncode == 0:
                    subprocess.run([
                        "espeak", "-w", str(output_path), text
                    ], check=True)
                    logger.info(f"espeak synthesized: {output_path}")
                    return True
            
            elif system == "nt":
                # Windows - PowerShell SAPI
                ps_script = f'''
                Add-Type -AssemblyName System.Speech
                $synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
                $synth.SetOutputToWaveFile("{output_path}")
                $synth.Speak("{text.replace('"', '""')}")
                $synth.Dispose()
                '''
                subprocess.run(["powershell", "-Command", ps_script], check=True)
                logger.info(f"Windows SAPI synthesized: {output_path}")
                return True
                
        except Exception as e:
            logger.warning(f"System TTS failed: {e}")
        
        return False
    
    def get_audio_duration(self, audio_path: str | Path) -> float:
        """Get duration of audio file in seconds using ffprobe."""
        try:
            result = subprocess.run([
                "ffprobe", "-v", "error", "-show_entries",
                "format=duration", "-of", "default=noprint_wrappers=1:nokey=1",
                str(audio_path)
            ], capture_output=True, text=True, check=True)
            return float(result.stdout.strip())
        except Exception:
            logger.warning(f"Could not get duration for {audio_path}")
            return 0.0


# Global TTS engine instance
tts_engine = TTSEngine()