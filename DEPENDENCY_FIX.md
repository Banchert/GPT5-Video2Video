# การแก้ไขปัญหา Dependencies - GPT5 Video Translate

## ปัญหาที่พบ
```
ModuleNotFoundError: No module named 'pydantic_core._pydantic_core'
```

ปัญหานี้เกิดจาก version conflict ระหว่าง `pydantic` และ `pydantic-core` ที่ใช้ใน FastAPI

## วิธีแก้ไข

### วิธีที่ 1: ใช้สคริปต์อัตโนมัติ (แนะนำ)

#### สำหรับ Windows Command Prompt:
```cmd
fix_dependencies.bat
```

#### สำหรับ PowerShell:
```powershell
.\fix_dependencies.ps1
```

### วิธีที่ 2: แก้ไขด้วยตนเอง

#### ขั้นตอนที่ 1: ลบ virtual environment เดิม
```cmd
# Deactivate virtual environment
.venv\Scripts\deactivate.bat

# Remove virtual environment
rmdir /s /q .venv
```

#### ขั้นตอนที่ 2: สร้าง virtual environment ใหม่
```cmd
python -m venv .venv
.venv\Scripts\activate.bat
```

#### ขั้นตอนที่ 3: อัปเกรด pip
```cmd
python -m pip install --upgrade pip
```

#### ขั้นตอนที่ 4: ติดตั้ง pydantic และ pydantic-core ก่อน
```cmd
pip install pydantic==2.5.2 pydantic-core==2.14.5
```

#### ขั้นตอนที่ 5: ติดตั้ง dependencies อื่นๆ
```cmd
pip install -r requirements-fixed.txt
```

## ไฟล์ที่เกี่ยวข้อง

- `requirements-fixed.txt` - ไฟล์ requirements ที่แก้ไขแล้ว
- `fix_dependencies.bat` - สคริปต์สำหรับ Command Prompt
- `fix_dependencies.ps1` - สคริปต์สำหรับ PowerShell

## การตรวจสอบการติดตั้ง

หลังจากติดตั้งเสร็จ ให้ทดสอบด้วยคำสั่ง:

```cmd
python -c "import fastapi; import pydantic; print('Dependencies installed successfully!')"
```

## การเริ่มต้นใช้งาน

หลังจากแก้ไขปัญหาแล้ว:

1. เปิด Command Prompt หรือ PowerShell
2. ไปยังโฟลเดอร์โปรเจค
3. เปิดใช้งาน virtual environment:
   ```cmd
   .venv\Scripts\activate.bat
   ```
4. รันแอปพลิเคชัน:
   ```cmd
   python -m gpt5_video_translate
   ```

## ปัญหาอื่นๆ ที่อาจพบ

### ปัญหา: Permission denied
**วิธีแก้:** รัน Command Prompt หรือ PowerShell เป็น Administrator

### ปัญหา: Python not found
**วิธีแก้:** ตรวจสอบว่า Python ติดตั้งแล้วและอยู่ใน PATH

### ปัญหา: pip not found
**วิธีแก้:** อัปเกรด pip:
```cmd
python -m pip install --upgrade pip
```

## การติดตั้งแบบ Manual (ถ้าสคริปต์ไม่ทำงาน)

```cmd
# 1. ลบ virtual environment เดิม
rmdir /s /q .venv

# 2. สร้างใหม่
python -m venv .venv
.venv\Scripts\activate.bat

# 3. อัปเกรด pip
python -m pip install --upgrade pip

# 4. ติดตั้ง pydantic ก่อน
pip install pydantic==2.5.2 pydantic-core==2.14.5

# 5. ติดตั้ง FastAPI และ uvicorn
pip install fastapi==0.104.1 uvicorn[standard]==0.24.0

# 6. ติดตั้ง dependencies อื่นๆ
pip install typer rich pydub edge-tts yt-dlp faster-whisper numpy soundfile python-dotenv openai google-generativeai python-multipart cryptography ffmpeg-python gdown librosa scikit-learn requests python-magic
```

## การติดต่อขอความช่วยเหลือ

หากยังมีปัญหา กรุณาแจ้ง:
1. ระบบปฏิบัติการ
2. เวอร์ชัน Python
3. ข้อความ error ที่ได้รับ
4. ขั้นตอนที่ทำไปแล้ว
