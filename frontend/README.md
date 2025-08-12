# GPT5 Video Translate Frontend

🎬 **ระบบแปลวิดีโอและสร้างเสียงพากย์อัตโนมัติด้วย AI ใช้งานง่าย ได้ผลลัพธ์คุณภาพสูง**

## ✨ คุณสมบัติหลัก

### 🎯 การแปลวิดีโออัตโนมัติ
- รองรับวิดีโอจาก YouTube, Vimeo และไฟล์วิดีโอโดยตรง
- แปลภาษาไทย, อังกฤษ, จีน, ญี่ปุ่น, สเปน และภาษาอื่นๆ
- ใช้ AI ในการแปลที่แม่นยำและเป็นธรรมชาติ

### 🎭 การแยกผู้พูด (Speaker Diarization)
- ระบุและแยกเสียงผู้พูดหลายคนในวิดีโอ
- รักษาลักษณะเฉพาะของแต่ละตัวละคร
- สร้างเสียงพากย์ที่เหมาะสมกับแต่ละตัวละคร

### 🎵 การสังเคราะห์เสียง (TTS)
- สร้างเสียงพากย์คุณภาพสูง
- รองรับหลายภาษาและสำเนียง
- ปรับความเร็วและโทนเสียงได้

### 📱 Progressive Web App (PWA)
- ติดตั้งบนอุปกรณ์ได้เหมือนแอปมือถือ
- ทำงานแบบ offline ได้
- การแจ้งเตือนแบบ push notification

## 🚀 การติดตั้งและใช้งาน

### ความต้องการของระบบ
- Node.js 18+ 
- npm หรือ yarn
- Modern browser (Chrome, Firefox, Safari, Edge)

### การติดตั้ง

1. **Clone โปรเจค**
```bash
git clone https://github.com/your-repo/gpt5-video-translate.git
cd gpt5-video-translate/frontend
```

2. **ติดตั้ง Dependencies**
```bash
npm install
# หรือ
yarn install
```

3. **รัน Development Server**
```bash
npm run dev
# หรือ
yarn dev
```

4. **เปิดเบราว์เซอร์**
```
http://localhost:5173
```

### การ Build สำหรับ Production

```bash
npm run build
# หรือ
yarn build
```

## 🎨 การออกแบบ UI/UX

### 🎨 Modern Design System
- **Color Palette**: ใช้สีฟ้า-ม่วงเป็นหลัก สร้างความรู้สึกทันสมัยและน่าเชื่อถือ
- **Typography**: ใช้ Inter และ Noto Sans Thai สำหรับการแสดงผลที่ชัดเจน
- **Icons**: Font Awesome icons สำหรับ UI ที่เข้าใจง่าย

### 📱 Responsive Design
- **Desktop**: Layout แบบ 2 คอลัมน์ สำหรับหน้าจอใหญ่
- **Tablet**: ปรับ layout ให้เหมาะสมกับหน้าจอกลาง
- **Mobile**: Layout แบบ 1 คอลัมน์ พร้อม touch-friendly controls

### 🌙 Dark Mode Support
- สลับระหว่าง Light และ Dark mode ได้
- ปรับสีอัตโนมัติตามการตั้งค่าของระบบ
- จำการตั้งค่าไว้ใน localStorage

### ♿ Accessibility
- รองรับการใช้งานด้วย keyboard
- Screen reader friendly
- High contrast mode support
- Reduced motion support

## 🔧 การตั้งค่า

### Environment Variables
สร้างไฟล์ `.env.local` ในโฟลเดอร์ frontend:

```env
VITE_API_BASE=http://localhost:8000
VITE_APP_NAME=GPT5 Video Translate
VITE_APP_VERSION=1.0.0
```

### การตั้งค่า Backend
- **OpenAI**: ใช้ GPT models สำหรับการแปล
- **OpenRouter**: รองรับหลาย AI models
- **Google Gemini**: ใช้ Google's AI models
- **Offline**: ใช้โมเดลที่ติดตั้งในเครื่อง

## 📁 โครงสร้างไฟล์

```
frontend/
├── public/
│   ├── manifest.json          # PWA manifest
│   ├── sw.js                  # Service Worker
│   └── icons/                 # App icons
├── src/
│   ├── components/
│   │   ├── VideoTranslator.tsx    # หน้าหลัก
│   │   ├── FileUpload.tsx         # อัปโหลดไฟล์
│   │   ├── ProgressBar.tsx        # แถบความคืบหน้า
│   │   └── ...                   # Components อื่นๆ
│   ├── hooks/
│   │   ├── useWebSocket.ts        # WebSocket hook
│   │   └── useTranslationJob.ts   # Job management
│   ├── types/
│   │   └── video-translation.ts   # TypeScript types
│   ├── App.tsx                    # App component
│   ├── main.tsx                   # Entry point
│   └── index.css                  # Global styles
├── package.json
└── README.md
```

## 🎯 การใช้งาน

### 1. อัปโหลดวิดีโอ
- **ลิงก์วิดีโอ**: ใส่ลิงก์ YouTube หรือวิดีโอออนไลน์
- **อัปโหลดไฟล์**: ลากไฟล์มาวางหรือคลิกเลือกไฟล์
- รองรับ: MP4, MOV, MKV, AVI และอื่นๆ

### 2. เลือกภาษาเป้าหมาย
- เลือกภาษาที่ต้องการแปล
- รองรับ 8 ภาษา: ไทย, อังกฤษ, จีน, ญี่ปุ่น, สเปน, ฝรั่งเศส, เยอรมัน, เกาหลี

### 3. ตั้งค่า AI Backend
- **OpenAI**: GPT-4, GPT-3.5 Turbo
- **OpenRouter**: Claude, Gemini, Llama และอื่นๆ
- **Google Gemini**: Gemini Pro, Gemini Flash
- **Offline**: โมเดลในเครื่อง

### 4. เริ่มประมวลผล
- ระบบจะแสดงความคืบหน้าแบบ real-time
- สามารถดู logs และสถานะได้
- แจ้งเตือนเมื่อเสร็จสิ้น

### 5. ดาวน์โหลดผลลัพธ์
- วิดีโอที่มีเสียงพากย์ใหม่
- ไฟล์คำบรรยาย (SRT, VTT)
- ไฟล์เสียงแยก

## 🔍 การแก้ไขปัญหา

### ปัญหาที่พบบ่อย

1. **ไม่สามารถเชื่อมต่อ API ได้**
   - ตรวจสอบว่า backend กำลังรันอยู่
   - ตรวจสอบ URL ใน environment variables
   - ตรวจสอบ firewall settings

2. **ไฟล์อัปโหลดไม่ได้**
   - ตรวจสอบขนาดไฟล์ (ไม่เกิน 500MB)
   - ตรวจสอบรูปแบบไฟล์ที่รองรับ
   - ลองใช้ลิงก์วิดีโอแทน

3. **การแปลไม่แม่นยำ**
   - ตรวจสอบคุณภาพเสียงในวิดีโอ
   - ลองเปิดใช้ Speaker Diarization
   - เปลี่ยน AI Backend

4. **PWA ไม่ทำงาน**
   - ตรวจสอบ HTTPS (จำเป็นสำหรับ PWA)
   - ล้าง cache และ reinstall
   - ตรวจสอบ browser support

### การ Debug

```bash
# เปิด Developer Tools
F12 หรือ Ctrl+Shift+I

# ดู Console logs
Console tab

# ตรวจสอบ Network requests
Network tab

# ตรวจสอบ Service Worker
Application > Service Workers
```

## 🤝 การมีส่วนร่วม

### การรายงาน Bug
1. ตรวจสอบว่าเป็น bug ใหม่
2. สร้าง issue ใน GitHub
3. อธิบายขั้นตอนการทำซ้ำ
4. แนบ screenshots หรือ logs

### การส่ง Pull Request
1. Fork โปรเจค
2. สร้าง feature branch
3. Commit changes
4. สร้าง Pull Request

## 📄 License

MIT License - ดูรายละเอียดใน [LICENSE](../LICENSE)

## 🙏 ขอบคุณ

- **OpenAI** สำหรับ GPT models
- **Google** สำหรับ Gemini API
- **Font Awesome** สำหรับ icons
- **Tailwind CSS** สำหรับ styling
- **React** และ **Vite** สำหรับ framework

---

**🎬 สร้างโดยทีม GPT5 Video Translate**

*"แปลวิดีโอให้เป็นเรื่องง่าย"*
