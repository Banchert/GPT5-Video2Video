# RVC Models Directory

โฟลเดอร์นี้เก็บโมเดล RVC สำหรับระบบ TTS-VICTOR ที่ได้ย้ายมาจาก TTS-VICTOR/logs

## โมเดลที่มีอยู่:

### JO
- ไฟล์: JO_800e_36800s.pth, JO.index
- ประเภท: RVC Voice Model

### knomjean  
- ไฟล์: knomjean.pth, knomjean.index
- ประเภท: RVC Voice Model

### STS73
- ไฟล์: STS73.pth, added_IVF1478_Flat_nprobe_1_STS73_v2.index
- ประเภท: RVC Voice Model

### YingyongYodbuangarm
- ไฟล์: YingyongYodbuangarm.pth, added_IVF624_Flat_nprobe_1_YingyongYodbuangarm_v2.index
- ประเภท: RVC Voice Model

## การใช้งาน:

```python
from gpt5_video_translate.tts.victor_tts import TTSRVCCore

# ใช้ path ใหม่
core = TTSRVCCore(models_dir="gpt5_video_translate/tts/victor_tts/models")

# ตรวจสอบโมเดลที่มีอยู่
models = core.get_available_rvc_models()
print(models)  # ['JO', 'knomjean', 'STS73', 'YingyongYodbuangarm']
```

## หมายเหตุ:

โมเดลเหล่านี้ถูกย้ายมาจากโปรเจ็กต์ TTS-VICTOR เดิม เพื่อประหยัดพื้นที่และให้ระบบใหม่สามารถใช้งานได้โดยไม่ต้องพึ่งพาโปรเจ็กต์เดิม

**สำคัญ**: ไฟล์โมเดลจริง (.pth และ .index) ต้องคัดลอกมาจาก TTS-VICTOR/logs ด้วยตัวเองก่อนการใช้งาน
