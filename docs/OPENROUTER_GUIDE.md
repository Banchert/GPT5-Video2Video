# OpenRouter API Integration

## 🚀 **ระบบรองรับ OpenRouter ที่สมบูรณ์**

### ✅ **ฟีเจอร์ที่เพิ่มเข้ามา:**
- 📋 **รายการโมเดลครบถ้วน** - มากกว่า 30+ โมเดลจาก providers ต่างๆ
- 💡 **คำแนะนำอัจฉริยะ** - แบ่งหมวดหมู่ตามงบประมาณและคุณภาพ
- 💰 **ข้อมูลราคา** - แสดงราคาต่อ 1M tokens
- 📏 **ข้อมูล Context Length** - รองรับข้อความยาวแค่ไหน
- 🎯 **คำแนะนำเฉพาะทาง** - โมเดลที่เหมาะกับการแปลภาษา

## 🏆 **โมเดลที่แนะนำสำหรับการแปลภาษา**

### 💰 **หมวดหมู่: คุ้มค่า (Budget)**
| โมเดล | Provider | ราคา/1M tokens | Context | เหมาะสำหรับ |
|-------|----------|----------------|---------|-------------|
| `google/gemini-flash-1.5` | Google | $0.075 | 1M tokens | วิดีโอยาวๆ งบประมาณจำกัด |
| `mistralai/mistral-7b-instruct` | Mistral AI | $0.14 | 32K tokens | การแปลทั่วไป คุ้มค่า |
| `anthropic/claude-3-haiku` | Anthropic | $0.25 | 200K tokens | การแปลทั่วไป เร็วและถูก |
| `meta-llama/llama-3.1-8b-instruct` | Meta | $0.20 | 8K tokens | การแปลทั่วไป ราคาประหยัด |

### ⚖️ **หมวดหมู่: สมดุล (Balanced)**
| โมเดล | Provider | ราคา/1M tokens | Context | เหมาะสำหรับ |
|-------|----------|----------------|---------|-------------|
| `openai/gpt-4o-mini` | OpenAI | $0.15 | 128K tokens | **การแปลทั่วไป คุ้มค่า** ⭐ |
| `anthropic/claude-3.5-sonnet` | Anthropic | $3.00 | 200K tokens | การแปลที่ต้องการความเข้าใจ context สูง |
| `google/gemini-pro` | Google | $0.50 | 1M tokens | การแปลที่ต้องการคุณภาพสูง |
| `mistralai/mixtral-8x7b-instruct` | Mistral AI | $0.24 | 32K tokens | การแปลที่ต้องการคุณภาพสูง |

### 🏆 **หมวดหมู่: คุณภาพสูง (Premium)**
| โมเดล | Provider | ราคา/1M tokens | Context | เหมาะสำหรับ |
|-------|----------|----------------|---------|-------------|
| `openai/gpt-4o` | OpenAI | $5.00 | 128K tokens | **การแปลที่ต้องการความแม่นยำสูงสุด** ⭐ |
| `openai/gpt-4-turbo` | OpenAI | $10.00 | 128K tokens | การแปลที่ซับซ้อน |
| `microsoft/wizardlm-2-8x22b` | Microsoft | $0.60 | 64K tokens | การแปลที่ซับซ้อน |
| `qwen/qwen2.5-72b-instruct` | Alibaba | $0.80 | 32K tokens | การแปลที่ต้องการคุณภาพสูงสุด |

## 🎯 **คำแนะนำเฉพาะทาง**

### 📹 **สำหรับวิดีโอยาวๆ:**
- **แนะนำ:** `google/gemini-flash-1.5` (รองรับ 1M tokens)
- **เหตุผล:** ราคาถูกมาก รองรับ context ยาวมาก

### 🌍 **สำหรับการแปลที่ต้องการความแม่นยำสูง:**
- **แนะนำ:** `openai/gpt-4o` หรือ `anthropic/claude-3.5-sonnet`
- **เหตุผล:** เข้าใจ context ได้ดี แปลได้เป็นธรรมชาติ

### 💻 **สำหรับเนื้อหาที่เกี่ยวข้องกับโค้ด:**
- **แนะนำ:** `deepseek-ai/deepseek-coder-33b-instruct`
- **เหตุผล:** เก่งเรื่องการเขียนโค้ดและเทคนิค

### 🎭 **สำหรับการแปลที่ต้องการความเข้าใจอารมณ์:**
- **แนะนำ:** `anthropic/claude-3.5-sonnet`
- **เหตุผล:** เก่งเรื่องการเข้าใจบริบทและความหมาย

## 🔧 **การกำหนดค่า**

### 1. **ตั้งค่า API Key**
```bash
# ในไฟล์ .env
OPENROUTER_API_KEY=your_openrouter_api_key_here
TRANSLATION_BACKEND=openrouter
OPENROUTER_MODEL=openai/gpt-4o-mini
```

### 2. **เลือกโมเดลใน Frontend**
- ไปที่หน้าเว็บ
- เลือก "OpenRouter" ใน Backend การแปล
- เลือกโมเดลที่ต้องการจาก dropdown
- ดูข้อมูลราคาและคำอธิบาย

### 3. **ใน Code (translator.py)**
```python
# Default model สำหรับ OpenRouter
model="openai/gpt-4o-mini"

# สามารถเปลี่ยนเป็นโมเดลอื่นได้:
# model="anthropic/claude-3.5-sonnet" 
# model="google/gemini-flash-1.5"
# model="mistralai/mistral-7b-instruct"
```

## 💡 **Tips การใช้งาน**

### 1. **เริ่มต้นด้วย GPT-4o-mini**
- คุ้มค่าและทำงานได้ดี
- ราคา $0.15/1M tokens
- รองรับ context 128K tokens

### 2. **ใช้ Gemini Flash สำหรับวิดีโอยาว**
- ราคาถูกมาก $0.075/1M tokens
- รองรับ context 1M tokens
- เหมาะสำหรับวิดีโอยาวๆ

### 3. **ใช้ Claude 3.5 Sonnet สำหรับงานที่ซับซ้อน**
- เข้าใจ context ได้ดี
- แปลได้เป็นธรรมชาติ
- รองรับ context 200K tokens

### 4. **เปรียบเทียบราคา**
- ดูราคาต่อ 1M tokens
- คำนวณต้นทุนตามความยาววิดีโอ
- เลือกโมเดลที่คุ้มค่าที่สุด

## 📊 **การคำนวณต้นทุน**

### ตัวอย่างการคำนวณ:
```
วิดีโอ 10 นาที = 600 วินาที
ข้อความประมาณ 1,000 คำ
Tokens ประมาณ 1,500 tokens

ใช้ GPT-4o-mini: $0.15/1M tokens
ต้นทุน: (1,500 / 1,000,000) × $0.15 = $0.000225

ใช้ Claude 3.5 Sonnet: $3.00/1M tokens  
ต้นทุน: (1,500 / 1,000,000) × $3.00 = $0.0045
```

## 🚨 **ข้อควรระวัง**

### 1. **API Key Security**
- อย่าเปิดเผย API Key ในโค้ด
- ใช้ไฟล์ .env และ .gitignore
- ตรวจสอบการใช้งานใน OpenRouter Dashboard

### 2. **Rate Limits**
- OpenRouter มี rate limits
- ใช้ queue system สำหรับงานหลายชิ้น
- ตรวจสอบ quota ใน dashboard

### 3. **Model Availability**
- บางโมเดลอาจไม่พร้อมใช้งาน
- ตรวจสอบสถานะใน OpenRouter
- มี fallback models

## 🔍 **การแก้ไขปัญหา**

### 1. **Authentication Error (401)**
```bash
# ตรวจสอบ API Key
echo $OPENROUTER_API_KEY

# ตรวจสอบใน .env
cat .env | grep OPENROUTER
```

### 2. **Model Not Found**
```bash
# ตรวจสอบรายการโมเดล
curl http://localhost:8000/models/openrouter

# ตรวจสอบ openrouter_models.json
cat openrouter_models.json
```

### 3. **Rate Limit Exceeded**
- ลดจำนวน concurrent requests
- ใช้ queue system
- ตรวจสอบ quota ใน dashboard

## 📚 **แหล่งข้อมูลเพิ่มเติม**

- [OpenRouter Documentation](https://openrouter.ai/docs)
- [OpenRouter Models](https://openrouter.ai/models)
- [OpenRouter Pricing](https://openrouter.ai/pricing)
- [OpenRouter Dashboard](https://openrouter.ai/keys)

## 🎉 **สรุป**

OpenRouter ให้คุณเข้าถึง AI models มากกว่า 100+ ตัวผ่าน API เดียว ด้วยราคาที่แข่งขันได้และประสิทธิภาพสูง เหมาะสำหรับการแปลวิดีโอที่ต้องการความยืดหยุ่นและคุ้มค่า

**เริ่มต้นด้วย GPT-4o-mini และปรับเปลี่ยนตามความต้องการ!** 🚀
