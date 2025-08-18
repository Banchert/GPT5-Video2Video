# คู่มือการแปลวิดีโอผ่าน URL

## ภาพรวม
ระบบ GPT5 Video Translate ตอนนี้รองรับการแปลวิดีโอโดยตรงจาก URL โดยไม่ต้องดาวน์โหลดไฟล์มาที่เครื่องก่อน

## ฟีเจอร์ที่รองรับ

### 🌐 แพลตฟอร์มที่รองรับ
- **YouTube**: youtube.com/watch?v=..., youtu.be/..., shorts, live streams
- **Facebook**: facebook.com/.../videos/..., fb.com/watch
- **Google Drive**: drive.google.com/file/...
- **วิดีโอไฟล์โดยตรง**: .mp4, .avi, .mov, .mkv และอื่นๆ

### ⚡ การทำงาน
1. **ป้อน URL**: ใส่ลิงก์วิดีโอในช่อง URL
2. **ประมวลผล**: ระบบจะดาวน์โหลดและประมวลผลวิดีโอ
3. **แปลภาษา**: แปลเสียงพูดเป็นภาษาปลายทาง
4. **สร้างเสียง**: สร้างเสียงพูดใหม่ด้วย TTS
5. **รวมไฟล์**: รวมเสียงและวิดีโอเป็นไฟล์สุดท้าย

## วิธีการใช้งาน

### 1. เปิดหน้า Upload
- คลิกที่แท็บ "Upload" ในแอปพลิเคชัน

### 2. ป้อน URL วิดีโอ
- ใส่ลิงก์วิดีโอในช่อง "ลิงก์วิดีโอ YouTube, Facebook, หรือ URL อื่นๆ"
- ตัวอย่าง:
  ```
  https://youtube.com/watch?v=dQw4w9WgXcQ
  https://youtu.be/dQw4w9WgXcQ
  https://facebook.com/username/videos/123456789
  ```

### 3. เริ่มการแปล
- คลิกปุ่ม "🎬 เริ่มแปลวิดีโอจาก URL"
- ระบบจะเริ่มประมวลผล URL และดาวน์โหลดวิดีโอ

### 4. ติดตามความคืบหน้า
- ดูสถานะการประมวลผลในแท็บ "Processing"
- ระบบจะแสดงความคืบหน้าแบบ real-time ผ่าน WebSocket

## การตั้งค่า

### ภาษา
- **ภาษาต้นฉบับ**: auto (ตรวจจับอัตโนมัติ)
- **ภาษาปลายทาง**: ไทย (ค่าเริ่มต้น)

### ระบบแปลภาษา
- **Offline**: ใช้โมเดล NLLB ในเครื่อง (แนะนำ)
- **OpenRouter**: ใช้ API ออนไลน์ (ต้องมี API Key)

### TTS Engine
- **Edge TTS**: คุณภาพดี เร็ว (ค่าเริ่มต้น)
- **Google Cloud TTS**: คุณภาพสูง
- **RVC**: เสียงคล้ายต้นฉบับ

## ข้อจำกัด

### ขนาดไฟล์
- **YouTube**: ไม่จำกัด (ขึ้นอยู่กับความยาววิดีโอ)
- **Facebook**: ไม่จำกัด
- **ไฟล์โดยตรง**: ขนาดสูงสุด 2GB

### เวลาการประมวลผล
- **วิดีโอ 1 นาที**: ประมาณ 2-5 นาที
- **วิดีโอ 10 นาที**: ประมาณ 15-30 นาที
- **วิดีโอ 1 ชั่วโมง**: ประมาณ 1-3 ชั่วโมง

## การแก้ไขปัญหา

### URL ไม่สามารถประมวลผลได้
1. ตรวจสอบว่า URL ถูกต้องและเข้าถึงได้
2. ตรวจสอบว่าแพลตฟอร์มรองรับ
3. ลองใช้ VPN หากมีการบล็อกภูมิภาค

### การแปลล้มเหลว
1. ตรวจสอบการเชื่อมต่ออินเทอร์เน็ต
2. ตรวจสอบ API Key (หากใช้ OpenRouter)
3. ลองเปลี่ยนการตั้งค่า TTS หรือระบบแปล

### ไฟล์ไม่ดาวน์โหลด
1. ตรวจสอบสิทธิ์การเข้าถึงวิดีโอ
2. ลองใช้ URL อื่น
3. ตรวจสอบการตั้งค่า firewall

## API Endpoints

### เริ่มการแปล URL
```
POST /api/process-url
```

**Parameters:**
- `url`: URL ของวิดีโอ
- `source_language`: ภาษาต้นฉบับ (default: auto)
- `target_language`: ภาษาปลายทาง (default: th)
- `translation_backend`: ระบบแปล (default: offline)
- `processing_mode`: โหมดการประมวลผล (default: enhanced_offline)
- `tts_engine`: เครื่อง TTS (default: edge_tts)
- `voice_type`: ประเภทเสียง (default: female)

### ดูสถานะ Job
```
GET /api/job-status/{job_id}
```

## ตัวอย่างการใช้งาน

### ตัวอย่าง 1: แปลวิดีโอ YouTube เป็นภาษาไทย
```bash
curl -X POST "http://localhost:8181/api/process-url" \
  -F "url=https://youtube.com/watch?v=dQw4w9WgXcQ" \
  -F "target_language=th" \
  -F "translation_backend=offline"
```

### ตัวอย่าง 2: แปลวิดีโอ Facebook เป็นภาษาอังกฤษ
```bash
curl -X POST "http://localhost:8181/api/process-url" \
  -F "url=https://facebook.com/username/videos/123456789" \
  -F "target_language=en" \
  -F "translation_backend=openrouter"
```

## การพัฒนาต่อ

### ฟีเจอร์ที่กำลังพัฒนา
- รองรับ Instagram Reels
- รองรับ TikTok
- รองรับ Twitter/X
- การแปลหลายภาษาพร้อมกัน
- การแปลแบบ batch processing

### การปรับแต่ง
- เพิ่มการตั้งค่า quality
- ปรับแต่งการตั้งค่า audio
- เพิ่มการตั้งค่า subtitle
- รองรับ custom TTS voices

## สนับสนุน

หากพบปัญหาหรือต้องการความช่วยเหลือ:
1. ตรวจสอบ logs ในโฟลเดอร์ `logs/`
2. ตรวจสอบการตั้งค่าใน `config.py`
3. สร้าง issue ใน GitHub repository
4. ติดต่อทีมพัฒนา

---

**หมายเหตุ**: ฟีเจอร์นี้ยังอยู่ในขั้นตอนการพัฒนา beta หากพบปัญหา กรุณารายงานให้ทราบ
