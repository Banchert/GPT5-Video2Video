# Enhanced Input Handler

## ภาพรวม

Enhanced Input Handler เป็นโมดูลใหม่ที่ปรับปรุงระบบการรับข้อมูลเข้าให้รองรับฟีเจอร์ที่หลากหลายมากขึ้น รวมถึง:

- **การอัปโหลดไฟล์** - รองรับไฟล์วิดีโอและเสียงหลายรูปแบบ
- **การดาวน์โหลดจาก URL** - YouTube, Facebook, Google Drive และ URL ทั่วไป
- **การตรวจสอบคุณภาพเสียง** - วิเคราะห์คุณภาพเสียงอัตโนมัติ
- **การแปลงไฟล์** - แปลงไฟล์เป็นรูปแบบกลางก่อนประมวลผล

## คุณสมบัติหลัก

### 1. รองรับ Input Sources หลายประเภท

```python
from gpt5_video_translate.input_handler import InputType

# Local files
input_type = InputType.LOCAL_FILE

# YouTube URLs
input_type = InputType.YOUTUBE_URL

# Facebook URLs  
input_type = InputType.FACEBOOK_URL

# Google Drive URLs
input_type = InputType.GOOGLE_DRIVE_URL

# Other URLs
input_type = InputType.OTHER_URL
```

### 2. การตรวจสอบคุณภาพเสียง

```python
from gpt5_video_translate.input_handler import AudioQuality

# คุณภาพเสียงระดับต่างๆ
AudioQuality.EXCELLENT  # 44.1kHz+, 320kbps+
AudioQuality.GOOD       # 22.05kHz+, 128kbps+
AudioQuality.ACCEPTABLE # 16kHz+, 64kbps+
AudioQuality.POOR       # ต่ำกว่ามาตรฐาน
```

### 3. รองรับไฟล์หลายรูปแบบ

#### วิดีโอ
- `.mp4`, `.avi`, `.mov`, `.mkv`, `.wmv`, `.flv`, `.webm`, `.m4v`

#### เสียง
- `.mp3`, `.wav`, `.flac`, `.aac`, `.ogg`, `.wma`, `.m4a`

#### รูปภาพ
- `.jpg`, `.jpeg`, `.png`, `.gif`, `.bmp`, `.tiff`

## การใช้งาน

### การใช้งานพื้นฐาน

```python
from gpt5_video_translate.input_handler import get_input_handler
from pathlib import Path

# สร้าง input handler
work_dir = Path("/path/to/work/directory")
input_handler = get_input_handler(work_dir)

# ประมวลผล input
input_info = await input_handler.process_input(
    input_source="https://youtube.com/watch?v=example",
    target_format="mp4"
)

print(f"Input type: {input_info.input_type.value}")
print(f"File size: {input_info.file_size} bytes")
print(f"Audio quality: {input_info.audio_quality.value}")
```

### การตรวจสอบไฟล์

```python
# ตรวจสอบความถูกต้องของไฟล์
is_valid, errors = input_handler.validate_file(file_path)

if not is_valid:
    print(f"File validation failed: {errors}")
else:
    print("File is valid for processing")
```

### การวิเคราะห์คุณภาพเสียง

```python
# วิเคราะห์คุณภาพเสียง
audio_quality = await input_handler._analyze_audio_quality(audio_file)
print(f"Audio quality: {audio_quality.value}")
```

## API Endpoints ใหม่

### 1. `/analyze-input`

วิเคราะห์ไฟล์หรือ URL ที่อัปโหลด

**Request:**
```bash
# วิเคราะห์ไฟล์
curl -X POST "http://localhost:8000/analyze-input" \
  -F "file=@video.mp4"

# วิเคราะห์ URL
curl -X POST "http://localhost:8000/analyze-input" \
  -F "url=https://youtube.com/watch?v=example"
```

**Response:**
```json
{
  "file_name": "video.mp4",
  "file_size": 1048576,
  "format_info": {
    "extension": ".mp4",
    "mime_type": "video/mp4",
    "size_bytes": 1048576
  },
  "audio_quality": "good",
  "is_valid": true,
  "errors": []
}
```

### 2. `/supported-formats`

ดูรายการรูปแบบไฟล์ที่รองรับ

**Request:**
```bash
curl "http://localhost:8000/supported-formats"
```

**Response:**
```json
{
  "video": [".mp4", ".avi", ".mov", ".mkv", ".wmv", ".flv", ".webm", ".m4v"],
  "audio": [".mp3", ".wav", ".flac", ".aac", ".ogg", ".wma", ".m4a"],
  "image": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff"]
}
```

## การติดตั้ง Dependencies

```bash
pip install -r requirements.txt
```

### Dependencies ที่เพิ่มใหม่

- `gdown>=4.7.1` - สำหรับ Google Drive
- `librosa>=0.10.1` - สำหรับการวิเคราะห์เสียง
- `scikit-learn>=1.3.0` - สำหรับการประมวลผลข้อมูล
- `requests>=2.31.0` - สำหรับการดาวน์โหลด URL
- `python-magic>=0.4.27` - สำหรับการตรวจสอบประเภทไฟล์

## การทดสอบ

รันไฟล์ทดสอบเพื่อตรวจสอบการทำงาน:

```bash
python test_input_handler.py
```

## การจัดการข้อผิดพลาด

### ข้อผิดพลาดทั่วไป

1. **File too large** - ไฟล์มีขนาดเกิน 2GB
2. **Unsupported format** - รูปแบบไฟล์ไม่รองรับ
3. **Download failed** - การดาวน์โหลดล้มเหลว
4. **Invalid URL** - URL ไม่ถูกต้อง

### การแก้ไขปัญหา

```python
try:
    input_info = await input_handler.process_input(url, "mp4")
    if input_info.error_message:
        print(f"Error: {input_info.error_message}")
        # จัดการข้อผิดพลาด
except Exception as e:
    print(f"Processing failed: {e}")
    # จัดการข้อผิดพลาด
```

## การปรับแต่ง

### การเปลี่ยนขนาดไฟล์สูงสุด

```python
# เปลี่ยนจาก 2GB เป็น 5GB
input_handler = EnhancedInputHandler(work_dir, max_file_size=5*1024*1024*1024)
```

### การเพิ่มรูปแบบไฟล์ที่รองรับ

```python
# เพิ่มรูปแบบใหม่
input_handler.supported_formats['video'].append('.3gp')
input_handler.supported_formats['audio'].append('.amr')
```

## การพัฒนาต่อ

### แผนการพัฒนาที่จะมา

1. **การรองรับ Cloud Storage** - AWS S3, Google Cloud Storage
2. **การประมวลผลแบบ Batch** - รองรับหลายไฟล์พร้อมกัน
3. **การตรวจสอบคุณภาพวิดีโอ** - วิเคราะห์ความละเอียด, เฟรมเรท
4. **การรองรับ Streaming** - รองรับ live streaming URLs

### การเพิ่ม Input Source ใหม่

```python
class CustomInputHandler(EnhancedInputHandler):
    def __init__(self, work_dir: Path):
        super().__init__(work_dir)
        # เพิ่ม URL patterns ใหม่
        self.url_patterns['custom_platform'] = [
            r'https://custom\.com/video/[\w-]+'
        ]
    
    async def _process_custom_platform_url(self, url: str, target_format: str):
        # ใช้ custom logic สำหรับ platform ใหม่
        pass
```

## ข้อควรระวัง

1. **การใช้งาน yt-dlp** - ต้องติดตั้ง FFmpeg สำหรับการแปลงไฟล์
2. **การใช้งาน librosa** - ใช้ทรัพยากร CPU/GPU มาก
3. **การดาวน์โหลดจาก URL** - ขึ้นอยู่กับความเร็วอินเทอร์เน็ต
4. **การจัดการไฟล์ชั่วคราว** - ต้องลบไฟล์ชั่วคราวหลังใช้งานเสร็จ

## การสนับสนุน

หากพบปัญหาหรือต้องการความช่วยเหลือ:

1. ตรวจสอบ logs ใน console
2. ตรวจสอบ dependencies ที่ติดตั้ง
3. ทดสอบด้วยไฟล์ตัวอย่าง
4. เปิด issue ใน GitHub repository
