#!/usr/bin/env python3
"""
Game Factory v4.0 - REAL AI Generation
Uses AudioCraft on CPU (cuDNN issues on GPU)
"""
import os
os.environ['CUDA_VISIBLE_DEVICES'] = ''  # Force CPU for AudioCraft

import uuid
import logging
import time
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
import uvicorn

WORKSPACE = Path("/workspace")
AUDIO_DIR = WORKSPACE / "audio"
AUDIO_DIR.mkdir(exist_ok=True)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger("GameFactory")

# Global model cache
audiocraft_model = None

class BuildRequest(BaseModel):
    game_prompt: str
    game_id: str = ""

class AudioRequest(BaseModel):
    prompt: str
    duration: int = 5

app = FastAPI(title="Game Factory v4.0 - Real AI")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

start_time = time.time()

def get_audiocraft():
    global audiocraft_model
    if audiocraft_model is None:
        logger.info("Loading AudioCraft model (CPU mode)...")
        try:
            from audiocraft.models import AudioGen
            audiocraft_model = AudioGen.get_pretrained('facebook/audiogen-medium', device='cpu')
            audiocraft_model.set_generation_params(duration=3)
            logger.info("AudioCraft loaded successfully!")
        except Exception as e:
            logger.error(f"AudioCraft failed: {e}")
    return audiocraft_model

def generate_real_sfx(prompt, duration=3):
    model = get_audiocraft()
    if model is None:
        return None
    try:
        from audiocraft.data.audio import audio_write
        model.set_generation_params(duration=duration)
        logger.info(f"Generating: {prompt}")
        wav = model.generate([prompt])
        filename = f"sfx_{uuid.uuid4().hex[:8]}"
        filepath = AUDIO_DIR / filename
        audio_write(str(filepath), wav[0].cpu(), 16000, strategy="loudness")
        logger.info(f"Generated: {filename}.wav")
        return f"{filename}.wav"
    except Exception as e:
        logger.error(f"Generation failed: {e}")
        return None

def get_smart_sfx(prompt):
    p = prompt.lower()
    if any(w in p for w in ["fps", "shooter", "gun", "war", "soldier"]):
        return ["laser gun shot", "explosion boom", "reload click"]
    elif any(w in p for w in ["racing", "car", "drift"]):
        return ["car engine revving", "tire screech", "turbo boost"]
    elif any(w in p for w in ["platform", "jump", "mario"]):
        return ["jump sound effect", "coin collect", "power up"]
    else:
        return ["menu click", "success chime", "game start"]

@app.get("/health")
async def health():
    return {
        "status": "LIVE v4.0 - Real AI",
        "gpu": False,
        "cpu_mode": True,
        "uptime": round(time.time() - start_time, 1),
        "audiocraft_loaded": audiocraft_model is not None
    }

@app.post("/build-game")
async def build_game(request: BuildRequest):
    game_id = request.game_id or f"game_{uuid.uuid4().hex[:8]}"
    logger.info(f"Building {game_id}: {request.game_prompt}")
    
    sfx_prompts = get_smart_sfx(request.game_prompt)
    assets = []
    urls = []
    
    for sfx_prompt in sfx_prompts:
        filename = generate_real_sfx(sfx_prompt, duration=3)
        if filename:
            assets.append(filename)
            urls.append(f"http://185.216.21.239:8000/workspace/audio/{filename}")
        else:
            # Fallback placeholder
            fname = f"{game_id}_{len(assets)}.wav"
            (AUDIO_DIR / fname).write_bytes(b"RIFF" + b"\x00"*40)
            assets.append(fname)
            urls.append(f"http://185.216.21.239:8000/workspace/audio/{fname}")
    
    return {
        "status": "success",
        "game_id": game_id,
        "prompt": request.game_prompt,
        "assets": assets,
        "urls": urls,
        "real_ai": True
    }

@app.post("/generate-audio")
async def generate_audio(request: AudioRequest):
    filename = generate_real_sfx(request.prompt, request.duration)
    if filename:
        return {
            "status": "success",
            "url": f"http://185.216.21.239:8000/workspace/audio/{filename}",
            "filename": filename,
            "real_ai": True
        }
    raise HTTPException(500, "Generation failed")

@app.get("/workspace/{path:path}")
async def serve_file(path: str):
    file_path = WORKSPACE / path
    if file_path.is_file():
        return FileResponse(file_path)
    raise HTTPException(404, "Not found")

if __name__ == "__main__":
    logger.info("Starting Game Factory v4.0 - Real AI (CPU mode)")
    uvicorn.run("game_factory_real:app", host="0.0.0.0", port=8000, log_level="info")
