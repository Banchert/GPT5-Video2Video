# 🔧 Troubleshooting Guide - GPT5 Video Translate

## การแก้ปัญหาเบื้องต้น

### ❌ Error: "google.generativeai" could not be resolved

**สาเหตุ**: ยังไม่ได้ติดตั้ง dependencies

**วิธีแก้:**
```bash
pip install -r requirements.txt
```

หรือรันไฟล์ setup:
```bash
# Windows
setup.bat

# Python
python setup.py
```

---

### ❌ Error: Backend server ไม่เริ่ม

**วิธีแก้:**

1. **ตรวจสอบ dependencies:**
```bash
pip install fastapi uvicorn python-multipart
```

2. **รันด้วยตนเอง:**
```bash
cd gpt5_video_translate/web
python app.py
```

3. **หรือใช้ uvicorn:**
```bash
uvicorn gpt5_video_translate.web.app:app --reload --host 0.0.0.0 --port 8000
```

---

### ❌ Error: Frontend ไม่เริ่ม

**วิธีแก้:**

1. **ตรวจสอบ Node.js:**
```bash
node --version
npm --version
```

2. **ติดตั้ง dependencies:**
```bash
cd frontend
npm install
```

3. **รัน dev server:**
```bash
npm run dev
```

---

### ❌ Error: API Key ไม่ทำงาน

**วิธีแก้:**

1. **ตรวจสอบ .env file:**
```env
OPENAI_API_KEY=sk-your-actual-key-here
GEMINI_API_KEY=your-gemini-key-here
OPENROUTER_API_KEY=sk-or-v1-your-key-here
```

2. **ตรวจสอบ API Key format:**
- OpenAI: เริ่มต้นด้วย `sk-`
- Gemini: เริ่มต้นด้วย `AI`
- OpenRouter: เริ่มต้นด้วย `sk-or-v1-`

3. **ทดสอบ API Key ใน browser console:**
```javascript
localStorage.getItem('gpt5_openai_key')
```

---

### ❌ Error: CORS หรือ Connection Error

**สาเหตุ**: Frontend ไม่สามารถเชื่อมต่อ Backend

**วิธีแก้:**

1. **ตรวจสอบ URL:**
- Backend: http://localhost:8000
- Frontend: http://localhost:5173

2. **ตรวจสอบ VITE_API_BASE:**
```bash
# ใน frontend/.env (ถ้ามี)
VITE_API_BASE=http://localhost:8000
```

---

### ❌ Error: FFmpeg not found

**วิธีแก้:**

**Windows:**
1. Download FFmpeg จาก https://ffmpeg.org/download.html
2. แตกไฟล์ไปที่ C:\ffmpeg
3. เพิ่ม C:\ffmpeg\bin ใน PATH

**หรือใช้ Chocolatey:**
```powershell
choco install ffmpeg
```

**MacOS:**
```bash
brew install ffmpeg
```

**Linux:**
```bash
sudo apt install ffmpeg
```

---

### ⚙️ การตั้งค่าเพิ่มเติม

#### 1. เปลี่ยน Port
```bash
# Backend
uvicorn gpt5_video_translate.web.app:app --port 8001

# Frontend
npm run dev -- --port 5174
```

#### 2. Debug Mode
```bash
# ใน .env
DEBUG=true
LOG_LEVEL=DEBUG
```

#### 3. GPU Support (CUDA)
```bash
# ใน .env
DEVICE=cuda
```

---

### 🆘 ขั้นตอนการ Debug

1. **ตรวจสอบ logs ใน Terminal**
2. **เปิด Browser Developer Tools (F12)**
3. **ดู Network tab สำหรับ API calls**
4. **ตรวจสอบ Console สำหรับ JavaScript errors**

---

### 📞 การขอความช่วยเหลือ

หากยังมีปัญหา โปรด:
1. **Screenshot error message**
2. **Copy terminal output**
3. **ระบุขั้นตอนที่ทำก่อนเกิดปัญหา**
4. **ระบุระบบปฏิบัติการ และ version**

---

### ✅ การทดสอบระบบ

**ทดสอบ Backend:**
```bash
curl http://localhost:8000/health
# ควรได้ {"status": "ok"}
```

**ทดสอบ Frontend:**
- เปิด http://localhost:5173
- ควรเห็นหน้า UI ที่สวยงาม

**ทดสอบ API:**
- ใส่ API Key
- อัพโหลดวิดีโอสั้นๆ ทดสอบ
- ดูว่าประมวลผลได้หรือไม่
