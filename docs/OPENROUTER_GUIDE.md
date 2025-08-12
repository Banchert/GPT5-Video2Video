# OpenRouter API Integration

## รายการโมเดลที่แนะนำสำหรับการแปลภาษา

### 🏆 แนะนำสำหรับการแปลภาษา

#### 1. **OpenAI GPT-4 Omni Mini** 
- Model ID: `openai/gpt-4o-mini`
- ราคา: ~$0.15 / 1M tokens
- ข้อดี: คุ้มค่า แปลได้ดี เร็ว
- เหมาะสำหรับ: การใช้งานทั่วไป

#### 2. **OpenAI GPT-4 Omni**
- Model ID: `openai/gpt-4o`  
- ราคา: ~$5.00 / 1M tokens
- ข้อดี: คุณภาพสูงสุด เข้าใจ context ได้ดี
- เหมาะสำหรับ: งานที่ต้องการความแม่นยำสูง

#### 3. **Anthropic Claude 3.5 Sonnet**
- Model ID: `anthropic/claude-3.5-sonnet`
- ราคา: ~$3.00 / 1M tokens  
- ข้อดี: แปลภาษาได้เป็นธรรมชาติ เก่งเรื่อง context
- เหมาะสำหรับ: เนื้อหาที่ซับซ้อน

#### 4. **Google Gemini Flash 1.5**
- Model ID: `google/gemini-flash-1.5`
- ราคา: ~$0.075 / 1M tokens
- ข้อดี: ถูกมาก รองรับ context ยาว
- เหมาะสำหรับ: วิดีโอยาวๆ งบประมาณจำกัด

### 🔧 การกำหนดค่า

#### ใน Code (translator.py):
```python
# Default model สำหรับ OpenRouter
model="openai/gpt-4o-mini"

# สามารถเปลี่ยนเป็นโมเดลอื่นได้:
# model="anthropic/claude-3.5-sonnet" 
# model="google/gemini-flash-1.5"
```

#### Environment Variable:
```bash
OPENROUTER_MODEL=openai/gpt-4o-mini
```

### 💡 Tips การใช้งาน

1. **เริ่มต้นด้วย GPT-4o-mini** - คุ้มค่าและทำงานได้ดี
2. **ใช้ Claude 3.5 Sonnet** - สำหรับเนื้อหาที่ต้องการความเข้าใจลึก
3. **ใช้ Gemini Flash** - เมื่อต้องการประหยัดค่าใช้จ่าย
4. **ใช้ GPT-4o** - เมื่อต้องการคุณภาพสูงสุด

### 📊 การเปรียบเทียบราคา (ประมาณ)

| โมเดล | ราคาต่อ 1M tokens | เหมาะสำหรับ |
|-------|------------------|-------------|
| Gemini Flash 1.5 | $0.075 | งบน้อย |
| GPT-4o-mini | $0.15 | ใช้งานทั่วไป | 
| Claude 3 Haiku | $0.25 | เร็ว แปลสั้น |
| Claude 3.5 Sonnet | $3.00 | คุณภาพสูง |
| GPT-4o | $5.00 | สุดยอด |

### 🌐 การสมัคร OpenRouter

1. ไปที่ [openrouter.ai](https://openrouter.ai)
2. สร้างบัญชี  
3. ซื้อ credits
4. สร้าง API key
5. นำ API key มาใส่ในระบบ

### ⚠️ ข้อควรระวัง

- ราคาอาจเปลี่ยนแปลงตามเวลา
- ต้องมี credits ใน OpenRouter account
- บางโมเดลอาจมี rate limit
- ควรทดสอบโมเดลที่เหมาะกับงานก่อน
