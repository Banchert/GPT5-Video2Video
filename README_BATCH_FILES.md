# 🚀 GPT5 Video Translate - Batch Files Guide

## 📁 Batch Files ที่ใช้งานจริง:

### 1. **start_production.bat** ⭐ (แนะนำ)
```bash
.\start_production.bat
```
**คุณสมบัติ:**
- ✅ GPU RTX 4090 optimization
- ✅ Rate limiting สำหรับ TTS
- ✅ Environment variables ครบถ้วน
- ✅ Silent audio fallback
- ✅ Cache management
- ✅ Production ready

### 2. **start.bat** (พื้นฐาน)
```bash
.\start.bat
```
**คุณสมบัติ:**
- ✅ รัน server พื้นฐาน
- ⚠️ ไม่มี GPU optimization
- ⚠️ ไม่มี rate limiting

### 3. **StartWeb.bat** (เดิม)
```bash
.\StartWeb.bat
```
**คุณสมบัติ:**
- ✅ รัน server เดิม
- ⚠️ ไม่มีการปรับแต่งใหม่

## 🎯 แนะนำให้ใช้:

### **สำหรับการใช้งานจริง:**
```bash
.\start_production.bat
```

### **สำหรับการทดสอบ:**
```bash
.\start.bat
```

## 🌐 การเข้าใช้งาน:

เมื่อ server รันขึ้นแล้ว:
- **Web Interface**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## 🛠️ การหยุด Server:

กด `Ctrl + C` ใน command prompt

## 📊 ประสิทธิภาพที่คาดหวัง:

| Feature | start.bat | start_production.bat |
|---------|-----------|---------------------|
| GPU Support | ❌ | ✅ RTX 4090 |
| Rate Limiting | ❌ | ✅ Smart TTS |
| Error Handling | ⚠️ Basic | ✅ Advanced |
| Performance | 🐌 Slow | 🚀 4-5x Faster |
| Stability | ⚠️ May hang | ✅ Robust |

## 🎊 สรุป:

**ใช้ `.\start_production.bat` สำหรับการใช้งานจริง!**
