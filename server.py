from fastapi import FastAPI, File, UploadFile, Form
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image, ImageDraw, ImageFont, ExifTags
import io
import base64
from datetime import datetime

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_metadata_date(img):
    try:
        exif = img._getexif()
        if exif:
            for tag, value in exif.items():
                decoded = ExifTags.TAGS.get(tag, tag)
                if decoded == "DateTimeOriginal":
                    raw_date = value.split()[0] 
                    dt = datetime.strptime(raw_date, "%Y:%m:%d")
                    return dt.strftime("%d %b %Y")
    except Exception:
        pass
    return datetime.now().strftime("%d %b %Y")

@app.post("/upload-batch/")
async def upload_batch(
    file: UploadFile = File(...),
    custom_timestamp: str = Form(""),
    rotation_angle: int = Form(0),
    remove_old_stamp: bool = Form(False),
    crop_direction: str = Form("bottom"),
    crop_percent: int = Form(0),  # Default updated to 0
    stamp_color: str = Form("white")
):
    contents = await file.read()
    img = Image.open(io.BytesIO(contents))

    # 1. Execute Matrix Slicing Pipeline (Skips if percent is 0)
    if remove_old_stamp and crop_percent > 0:
        w, h = img.size
        slice_pixel = int(h * (crop_percent / 100))
        if crop_direction == "top":
            img = img.crop((0, slice_pixel, w, h))
        else:
            img = img.crop((0, 0, w, h - slice_pixel))

    # 2. Execute Rotation Adjustment Engine
    if rotation_angle in [90, 180, 270]:
        img = img.rotate(-rotation_angle, expand=True)

    # 3. Process Date String Formatting
    if custom_timestamp.strip():
        try:
            dt = datetime.strptime(custom_timestamp.strip(), "%Y:%m:%d")
            display_date = dt.strftime("%d %b %Y")
        except Exception:
            display_date = custom_timestamp
    else:
        display_date = get_metadata_date(img)

    # 4. Drawing Canvas Core Engine
    draw = ImageDraw.Draw(img)
    w, h = img.size
    
    font_size = max(20, int(h * 0.035))
    try:
        font = ImageFont.truetype("arial.ttf", font_size)
    except IOError:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), display_date, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]

    pos_x = (w - text_w) // 2
    pos_y = h - text_h - int(h * 0.04) 

    text_color = (255, 255, 255) if stamp_color == "white" else (0, 0, 0)
    shadow_color = (0, 0, 0) if stamp_color == "white" else (255, 255, 255)

    draw.text((pos_x + 2, pos_y + 2), display_date, fill=shadow_color, font=font)
    draw.text((pos_x, pos_y), display_date, fill=text_color, font=font)

    # 5. Output Data Pipeline Assembly
    buffered = io.BytesIO()
    img.save(buffered, format="JPEG", quality=95)
    img_str = base64.b64encode(buffered.getvalue()).decode("utf-8")

    return JSONResponse({
        "filename": file.filename,
        "stampedImage": f"data:image/jpeg;base64,{img_str}"
    })