# 🎬 VICTOR Video Translate

ระบบแปลวิดีโอและสร้างเสียงพากย์อัตโนมัติด้วย AI

## 🚀 การเริ่มต้นใช้งาน

### วิธีที่ 1: ใช้ start.bat (แนะนำ)
```bash
# เริ่มต้นด้วยพอร์ตเริ่มต้น
start.bat

# หรือใช้พอร์ตที่กำหนดเอง
start.bat port 3000
```

### วิธีที่ 2: ใช้ start_improved.bat
```bash
# เริ่มต้นด้วยการตั้งค่าขั้นสูง
start_improved.bat

# หรือใช้พอร์ตที่กำหนดเอง
start_improved.bat port 3000
```

### วิธีที่ 3: เริ่มต้นเฉพาะ Backend
```bash
# เริ่มต้นเฉพาะ FastAPI server
run_backend.bat
```

## 📁 โครงสร้างโปรเจค

```
VICTOR-VIDEO-TRANSLATE/
├── victor_video_translate/        # Backend Python code
│   ├── web/                       # FastAPI web server
│   ├── tts/                       # Text-to-Speech engines
│   ├── translation/                # Translation services
│   └── asr/                       # Speech recognition
├── frontend/                       # React frontend
├── start.bat                      # ตัวเริ่มต้นหลัก
├── start_improved.bat             # ตัวเริ่มต้นขั้นสูง
├── run_backend.bat                # เริ่มต้นเฉพาะ backend
└── restart_services.bat           # รีสตาร์ทบริการ
```

## 🔧 ความต้องการของระบบ

- Python 3.8+
- Node.js 16+
- npm หรือ yarn

## 📋 การติดตั้ง

1. **Clone โปรเจค**
```bash
git clone <repository-url>
cd VICTOR-VIDEO-TRANSLATE
```

2. **ติดตั้ง Python dependencies**
```bash
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

3. **ติดตั้ง Frontend dependencies**
```bash
cd frontend
npm install
```

## 🌐 พอร์ตที่ใช้

- **Backend**: 8181 (FastAPI)
- **Frontend**: 5959 (Vite dev server)

## 🛠️ การแก้ไขปัญหา

หากพบปัญหา "Failed to fetch":
1. ตรวจสอบว่า backend และ frontend กำลังทำงาน
2. ตรวจสอบ firewall
3. ลองใช้พอร์ตอื่น: `start.bat port 3000`

## 📚 เอกสารเพิ่มเติม

- [STARTUP_GUIDE.md](STARTUP_GUIDE.md) - คู่มือการเริ่มต้นใช้งาน
- [VIDEO_TRIMMING_GUIDE.md](VIDEO_TRIMMING_GUIDE.md) - คู่มือการตัดวิดีโอ

## 🤝 การสนับสนุน

หากมีปัญหาหรือคำถาม กรุณาสร้าง issue ใน GitHub repository
