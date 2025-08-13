# การแก้ไขปัญหา Upload HTTP 400: Bad Request

## ปัญหาที่พบ
- Frontend ส่ง request ไปที่ port 8000 แต่ backend รันที่ port 8001
- ทำให้เกิด HTTP 400: Bad Request เมื่อพยายาม upload ไฟล์

## สาเหตุ
1. **Port mismatch**: Frontend ใช้ port 8000, Backend ใช้ port 8001
2. **CORS configuration**: แม้ว่า CORS จะตั้งค่าให้ allow all origins แล้ว แต่ port ที่ผิดทำให้ request ไม่ถึง backend

## การแก้ไขที่ทำแล้ว

### 1. แก้ไข URL ใน Frontend
เปลี่ยนจาก `http://127.0.0.1:8000` เป็น `http://127.0.0.1:8001` ในไฟล์ต่อไปนี้:

#### `frontend/src/App.tsx`
```typescript
// เปลี่ยนจาก
const response = await fetch('http://127.0.0.1:8000/submit', {
// เป็น
const response = await fetch('http://127.0.0.1:8001/submit', {

// และเปลี่ยน URL อื่นๆ
const statusResponse = await fetch(`http://127.0.0.1:8001/status/${jobId}`);
<source src={`http://127.0.0.1:8001/download/${jobResult.job_id}`} />
href={`http://127.0.0.1:8001/download/${jobResult.job_id}`}
href={`http://127.0.0.1:8001/artifacts/${jobResult.job_id}`}
```

#### `frontend/src/components/VideoTranslator.tsx`
```typescript
// เปลี่ยนจาก
return `ws://127.0.0.1:8000/ws/${jobId}`
// เป็น
return `ws://127.0.0.1:8001/ws/${jobId}`
```

#### `frontend/src/hooks/useTranslationJob.ts`
```typescript
// เปลี่ยนจาก
return 'http://127.0.0.1:8000'
// เป็น
return 'http://127.0.0.1:8001'
```

### 2. เพิ่ม Debug Logging
เพิ่ม logging ใน backend เพื่อดูว่าเกิดอะไรขึ้น:

#### `gpt5_video_translate/web/app.py`
- เพิ่ม debug logging ในฟังก์ชัน `submit`
- เพิ่ม logging ในส่วนการ validate ไฟล์
- เพิ่ม logging ในส่วน error handling

#### `gpt5_video_translate/input_handler.py`
- เพิ่ม debug logging ในฟังก์ชัน `validate_file`
- เพิ่ม logging ในฟังก์ชัน `_is_audio_video`

### 3. ตรวจสอบ Backend Configuration
- Backend รันที่ port 8001 (ตามที่กำหนดใน `app.py`)
- CORS ตั้งค่าให้ allow all origins แล้ว
- Input handler รองรับไฟล์ video และ audio หลายรูปแบบ

## วิธีทดสอบ

### 1. ใช้ไฟล์ Test HTML
เปิดไฟล์ `test_upload.html` ในเบราว์เซอร์เพื่อทดสอบการ upload โดยตรง

### 2. ตรวจสอบ Backend Logs
เมื่อ upload ไฟล์ ให้ดู console ของ backend เพื่อดู debug logs

### 3. ตรวจสอบ Browser Console
เปิด Developer Tools ในเบราว์เซอร์เพื่อดู network requests และ console logs

## การแก้ไขเพิ่มเติม (ถ้าจำเป็น)

### 1. เปลี่ยน Backend Port
หากต้องการให้ backend รันที่ port 8000 แทน ให้แก้ไขใน `gpt5_video_translate/web/app.py`:

```python
uvicorn.run(app, host="0.0.0.0", port=8000)  # เปลี่ยนจาก 8001 เป็น 8000
```

### 2. ใช้ Environment Variable
สร้าง environment variable สำหรับ port:

```python
import os
port = int(os.getenv("PORT", "8001"))
uvicorn.run(app, host="0.0.0.0", port=port)
```

### 3. ใช้ Configuration File
สร้างไฟล์ config สำหรับ frontend:

```typescript
// frontend/src/config.ts
export const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || 'http://127.0.0.1:8001';
```

## สิ่งที่ต้องตรวจสอบ

1. **Backend กำลังรันอยู่หรือไม่**
   ```bash
   # ตรวจสอบว่า backend รันที่ port ไหน
   netstat -an | findstr :8001
   ```

2. **ไฟล์ที่ upload มีรูปแบบที่รองรับหรือไม่**
   - Video: .mp4, .avi, .mov, .mkv, .wmv, .flv, .webm, .m4v
   - Audio: .mp3, .wav, .flac, .aac, .ogg, .wma, .m4a

3. **ขนาดไฟล์ไม่เกิน 2GB**
   - Input handler จำกัดขนาดไฟล์ที่ 2GB

4. **CORS configuration**
   - Backend ตั้งค่า CORS ให้ allow all origins แล้ว

## การแก้ไขปัญหาเพิ่มเติม

หากยังมีปัญหา ให้ตรวจสอบ:

1. **Firewall settings** - อาจบล็อก port 8001
2. **Antivirus software** - อาจบล็อกการเชื่อมต่อ
3. **Network configuration** - อาจมี proxy หรือ firewall
4. **Backend dependencies** - อาจมี library ที่ขาดหายไป

## การทดสอบการเชื่อมต่อ

### 1. ทดสอบ Backend API
```bash
curl -X GET http://127.0.0.1:8001/health
```

### 2. ทดสอบ CORS
```bash
curl -X OPTIONS http://127.0.0.1:8001/submit \
  -H "Origin: http://localhost:3000" \
  -H "Access-Control-Request-Method: POST"
```

### 3. ทดสอบ Upload
```bash
curl -X POST http://127.0.0.1:8001/submit \
  -F "file=@test_video.mp4" \
  -F "target_language=th" \
  -F "translation_backend=openai" \
  -F "api_key=test-key"
```

## สรุป

ปัญหาหลักคือ **port mismatch** ระหว่าง frontend และ backend การแก้ไขโดยเปลี่ยน URL ใน frontend จาก port 8000 เป็น 8001 ควรจะแก้ปัญหาได้

หากยังมีปัญหา ให้ตรวจสอบ debug logs ที่เพิ่มเข้าไปเพื่อหาสาเหตุที่แท้จริง
