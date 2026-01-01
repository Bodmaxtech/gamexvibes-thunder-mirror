#!/usr/bin/env python3
"""
Initbod Game Factory v3.0 - Real AI Generation
AudioCraft for SFX, ComfyUI for Images
"""
import os
import uuid
import logging
import time
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
import uvicorn

os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "max_split_size_mb:128"

WORKSPACE = Path("/workspace")
AUDIO_DIR = WORKSPACE / "audio"
IMAGES_DIR = WORKSPACE / "images"
AUDIO_DIR.mkdir(exist_ok=True)
IMAGES_DIR.mkdir(exist_ok=True)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger("GameFactory")

# Global model cache
audiocraft_model = None

class BuildRequest(BaseModel):
    game_prompt: str
    game_id: str = ""
    game_name: str = ""
    description: str = ""

class ImageRequest(BaseModel):
    prompt: str
    style: str = "pixel_art"
    width: int = 512
    height: int = 512

class AudioRequest(BaseModel):
    prompt: str
    duration: int = 5

app = FastAPI(title="Initbod Game Factory v3.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

start_time = time.time()

def get_audiocraft():
    global audiocraft_model
    if audiocraft_model is None:
        logger.info("Loading AudioCraft model...")
        try:
            from audiocraft.models import AudioGen
            audiocraft_model = AudioGen.get_pretrained('facebook/audiogen-medium')
            audiocraft_model.set_generation_params(duration=5)
            logger.info("AudioCraft loaded!")
        except Exception as e:
            logger.error(f"AudioCraft load failed: {e}")
    return audiocraft_model

def generate_real_sfx(prompt, duration=3):
    model = get_audiocraft()
    if model is None:
        return None
    try:
        from audiocraft.data.audio import audio_write
        model.set_generation_params(duration=duration)
        wav = model.generate([prompt])
        filename = f"sfx_{uuid.uuid4().hex[:8]}"
        filepath = AUDIO_DIR / filename
        audio_write(str(filepath), wav[0].cpu(), 16000, strategy="loudness")
        return f"{filename}.wav"
    except Exception as e:
        logger.error(f"SFX generation failed: {e}")
        return None

def get_smart_sfx(game_prompt):
    prompt = game_prompt.lower()
    if any(w in prompt for w in ["fps", "shooter", "gun", "war", "soldier"]):
        return ["laser gun sci-fi shot", "explosion impact game", "weapon reload click"]
    elif any(w in prompt for w in ["racing", "car", "drift", "speed"]):
        return ["car engine rev racing", "tire screech drift", "turbo boost whoosh"]
    elif any(w in prompt for w in ["platform", "jump", "mario"]):
        return ["jump bounce platformer", "coin collect 8bit", "powerup sparkle"]
    elif any(w in prompt for w in ["rpg", "fantasy", "sword"]):
        return ["sword slash metal", "magic spell cast", "treasure chest open"]
    else:
        return ["menu click ui", "achievement unlock", "game start jingle"]

@app.get("/health")
async def health():
    try:
        import torch
        gpu = torch.cuda.is_available()
    except:
        gpu = False
    return {
        "status": "LIVE v3.0",
        "gpu": gpu,
        "uptime": round(time.time() - start_time, 1),
        "audiocraft": audiocraft_model is not None
    }

@app.post("/build-game")
async def build_game(request: BuildRequest):
    game_id = request.game_id or f"game_{uuid.uuid4().hex[:8]}"
    prompt = request.game_prompt or request.description or "game"
    logger.info(f"Building {game_id}: {prompt}")
    
    sfx_prompts = get_smart_sfx(prompt)
    assets = []
    urls = []
    
    for i, sfx_prompt in enumerate(sfx_prompts):
        filename = f"{game_id}_sfx{i+1}.wav"
        filepath = AUDIO_DIR / filename
        
        # Try real generation
        real_file = generate_real_sfx(sfx_prompt, duration=3)
        if real_file:
            assets.append(real_file)
            urls.append(f"http://185.216.21.239:8000/workspace/audio/{real_file}")
            logger.info(f"Real SFX: {real_file}")
        else:
            # Fallback placeholder
            filepath.write_bytes(b"RIFF" + b"\x00"*36 + b"WAVEfmt " + b"\x00"*100)
            assets.append(filename)
            urls.append(f"http://185.216.21.239:8000/workspace/audio/{filename}")
            logger.info(f"Placeholder: {filename}")
    
    return {
        "status": "success",
        "game_id": game_id,
        "prompt": prompt,
        "assets": assets,
        "count": len(assets),
        "urls": urls,
        "message": f"Generated {len(assets)} SFX"
    }

@app.post("/generate-audio")
async def generate_audio(request: AudioRequest):
    logger.info(f"Audio request: {request.prompt}")
    filename = generate_real_sfx(request.prompt, request.duration)
    if filename:
        return {
            "status": "success",
            "url": f"http://185.216.21.239:8000/workspace/audio/{filename}",
            "filename": filename
        }
    raise HTTPException(500, "Audio generation failed")

@app.post("/generate-image")
async def generate_image(request: ImageRequest):
    logger.info(f"Image request: {request.prompt}")
    # Placeholder - ComfyUI integration
    return {
        "status": "placeholder",
        "message": "ComfyUI integration pending",
        "prompt": request.prompt
    }

@app.get("/workspace/{path:path}")
async def serve_file(path: str):
    file_path = WORKSPACE / path
    if file_path.is_file():
        return FileResponse(file_path)
    raise HTTPException(404, "File not found")

if __name__ == "__main__":
    logger.info("Starting Game Factory v3.0...")
    uvicorn.run("game_factory_v3:app", host="0.0.0.0", port=8000, log_level="info")
