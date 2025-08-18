"""
Narrative Generator - สร้าง narrative ที่น่าติดตามจากข้อความแปล
"""

import json
import asyncio
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path

from ..workflow_types import TranslatedSegment
from ..config import Config
from ..utils.logger import get_logger
from .narrative_styles import NarrativeStyles

logger = get_logger(__name__)

@dataclass
class StorytellingConfig:
    """การตั้งค่าสำหรับ Storytelling Mode"""
    style: str = "dramatic"  # dramatic|casual|documentary|adventure|romance|comedy
    perspective: str = "third_person"  # first_person|third_person|narrator
    length: str = "medium"  # short|medium|long|detailed
    combine_segments: bool = True  # รวมหลาย segments เป็น narrative paragraph
    add_emotions: bool = True  # เพิ่มอารมณ์และบรรยากาศ
    context_awareness: bool = True  # ใช้ข้อมูลจาก segments ก่อนหน้า
    target_language: str = "th"  # ภาษาเป้าหมาย

class NarrativeGenerator:
    """ตัวสร้าง narrative จากข้อความแปล"""
    
    def __init__(self, config: StorytellingConfig, api_config: Config):
        self.config = config
        self.api_config = api_config
        self.styles = NarrativeStyles.get_styles()
        self.current_style = self.styles.get(config.style, self.styles["dramatic"])
        self.context_memory: List[str] = []
        
    async def generate_narrative(self, translated_segments: List[TranslatedSegment]) -> List[TranslatedSegment]:
        """
        สร้าง narrative จาก translated segments
        
        Args:
            translated_segments: รายการ segments ที่แปลแล้ว
            
        Returns:
            รายการ segments ที่ปรับเป็น narrative แล้ว
        """
        logger.info(f"Starting narrative generation with style: {self.config.style}")
        
        if not translated_segments:
            logger.warning("No translated segments provided for narrative generation")
            return translated_segments
        
        try:
            # จัดกลุ่ม segments สำหรับการรวม
            segment_groups = self._group_segments(translated_segments)
            
            # สร้าง narrative สำหรับแต่ละกลุ่ม
            narrative_segments = []
            
            for group in segment_groups:
                narrative_text = await self._create_narrative_for_group(group)
                
                # สร้าง segment ใหม่ที่รวมเวลาของทั้งกลุ่ม
                combined_segment = self._combine_segments_with_narrative(group, narrative_text)
                narrative_segments.append(combined_segment)
                
                # เพิ่มลงใน context memory
                self._update_context_memory(narrative_text)
            
            logger.info(f"Generated {len(narrative_segments)} narrative segments from {len(translated_segments)} original segments")
            return narrative_segments
            
        except Exception as e:
            logger.error(f"Failed to generate narrative: {e}")
            logger.exception("Full traceback:")
            # Return original segments if narrative generation fails
            return translated_segments
    
    def _group_segments(self, segments: List[TranslatedSegment]) -> List[List[TranslatedSegment]]:
        """จัดกลุ่ม segments ตามการตั้งค่า"""
        if not self.config.combine_segments:
            # ไม่รวม segments - แต่ละ segment เป็นกลุ่มเดียว
            return [[segment] for segment in segments]
        
        length_guidelines = NarrativeStyles.get_length_guidelines()
        max_combine = length_guidelines[self.config.length]["combine_segments"]
        
        groups = []
        current_group = []
        
        for segment in segments:
            current_group.append(segment)
            
            # ตรวจสอบว่าควรปิดกลุ่มหรือไม่
            if (len(current_group) >= max_combine or 
                self._should_break_group(current_group)):
                groups.append(current_group)
                current_group = []
        
        # เพิ่มกลุ่มสุดท้าย
        if current_group:
            groups.append(current_group)
        
        return groups
    
    def _should_break_group(self, group: List[TranslatedSegment]) -> bool:
        """ตรวจสอบว่าควรแบ่งกลุ่มหรือไม่ (เช่น ช่วงเงียบยาว)"""
        if len(group) < 2:
            return False
        
        # ตรวจสอบช่วงห่างระหว่าง segments
        last_segment = group[-1]
        prev_segment = group[-2]
        gap = last_segment.base.start_time - prev_segment.base.end_time
        
        # หากช่วงห่างมากกว่า 3 วินาที ให้แบ่งกลุ่ม
        return gap > 3.0
    
    async def _create_narrative_for_group(self, segments: List[TranslatedSegment]) -> str:
        """สร้าง narrative สำหรับกลุ่ม segments"""
        
        # รวมข้อความจากทุก segment ในกลุ่ม
        combined_text = " ".join([seg.translated_text for seg in segments if seg.translated_text])
        
        if not combined_text.strip():
            return combined_text
        
        # สร้าง prompt สำหรับ AI
        prompt = self._build_narrative_prompt(combined_text, segments)
        
        try:
            # เรียกใช้ AI เพื่อสร้าง narrative
            narrative_text = await self._call_ai_for_narrative(prompt)
            
            # ปรับแต่งและตรวจสอบ narrative
            final_narrative = self._post_process_narrative(narrative_text)
            
            return final_narrative
            
        except Exception as e:
            logger.warning(f"AI narrative generation failed: {e}, using enhanced original text")
            # Fallback: ปรับปรุงข้อความเดิมแทน
            return self._enhance_original_text(combined_text)
    
    def _build_narrative_prompt(self, text: str, segments: List[TranslatedSegment]) -> str:
        """สร้าง prompt สำหรับ AI ในการสร้าง narrative"""
        
        # ข้อมูลเบื้องต้น
        style_info = self.current_style
        length_guidelines = NarrativeStyles.get_length_guidelines()[self.config.length]
        
        # Context จาก segments ก่อนหน้า
        context_text = ""
        if self.config.context_awareness and self.context_memory:
            recent_context = self.context_memory[-2:]  # ใช้ 2 ย่อหน้าล่าสุด
            context_text = f"บริบทก่อนหน้า: {' '.join(recent_context)}\n\n"
        
        # สร้าง prompt
        prompt = f"""
คุณเป็นนักเขียนมืออาชีพที่เชี่ยวชาญในการเล่าเรื่องภาษา{self.config.target_language} 
กรุณาเปลี่ยนข้อความต่อไปนี้ให้เป็นการเล่าเรื่องที่น่าติดตามและอ่านเพลิน

สไตล์การเล่าเรื่อง: {style_info.description}
- โทนเสียง: {style_info.tone}  
- ระดับความเข้มข้นทางอารมณ์: {style_info.emotional_intensity}
- จังหวะการเล่า: {style_info.pacing}
- มุมมอง: {self.config.perspective}

ความยาว: {length_guidelines['description']}
- คำต่อย่อหน้า: ไม่เกิน {length_guidelines['max_words_per_segment']} คำ
- ระดับรายละเอียด: {length_guidelines['detail_level']}

{context_text}ข้อความต้นฉบับ: "{text}"

กรุณาเปลี่ยนให้เป็นการเล่าเรื่องที่:
1. ใช้สไตล์ {style_info.name} ตามที่กำหนด
2. เพิ่มอารมณ์และบรรยากาศที่เหมาะสม
3. ใช้คำเชื่อมและการเปลี่ยนผ่านที่เป็นธรรมชาติ
4. รักษาความหมายหลักของเนื้อหาเดิม
5. เหมาะสมกับบริบทของเรื่อง

ตอบเฉพาะข้อความที่เป็นการเล่าเรื่องใหม่เท่านั้น ไม่ต้องอธิบายเพิ่มเติม:
"""
        
        return prompt.strip()
    
    async def _call_ai_for_narrative(self, prompt: str) -> str:
        """เรียกใช้ AI เพื่อสร้าง narrative"""
        
        # ตรวจสอบว่ามี API key หรือไม่
        if self.api_config.processing_mode == "online":
            if self.api_config.online_translation_provider == "gemini" and self.api_config.gemini_api_key:
                return await self._call_gemini_narrative(prompt)
            elif self.api_config.online_translation_provider == "openai" and self.api_config.openai_api_key:
                return await self._call_openai_narrative(prompt)
            elif self.api_config.online_translation_provider == "openrouter" and self.api_config.openrouter_api_key:
                return await self._call_openrouter_narrative(prompt)
        
        # Fallback: ใช้ simple narrative enhancement
        logger.info("No AI API available, using simple narrative enhancement")
        return self._simple_narrative_enhancement(prompt.split('ข้อความต้นฉบับ: "')[1].split('"')[0])
    
    async def _call_gemini_narrative(self, prompt: str) -> str:
        """เรียกใช้ Gemini API สำหรับสร้าง narrative"""
        try:
            import google.generativeai as genai
            
            genai.configure(api_key=self.api_config.gemini_api_key)
            model = genai.GenerativeModel(self.api_config.gemini_model or 'gemini-pro')
            
            response = await model.generate_content_async(prompt)
            return response.text.strip()
            
        except Exception as e:
            logger.error(f"Gemini narrative generation failed: {e}")
            raise
    
    async def _call_openai_narrative(self, prompt: str) -> str:
        """เรียกใช้ OpenAI API สำหรับสร้าง narrative"""
        try:
            import openai
            
            client = openai.AsyncOpenAI(api_key=self.api_config.openai_api_key)
            
            response = await client.chat.completions.create(
                model=self.api_config.openai_model or "gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "คุณเป็นนักเขียนมืออาชีพที่เชี่ยวชาญในการเล่าเรื่องภาษาไทยและลาว"},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=500,
                temperature=0.7
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"OpenAI narrative generation failed: {e}")
            raise
    
    async def _call_openrouter_narrative(self, prompt: str) -> str:
        """เรียกใช้ OpenRouter API สำหรับสร้าง narrative"""
        try:
            import aiohttp
            
            url = "https://openrouter.ai/api/v1/chat/completions"
            headers = {
                "Authorization": f"Bearer {self.api_config.openrouter_api_key}",
                "Content-Type": "application/json"
            }
            
            data = {
                "model": self.api_config.openrouter_model or "mistralai/mistral-7b-instruct:free",
                "messages": [
                    {"role": "system", "content": "คุณเป็นนักเขียนมืออาชีพที่เชี่ยวชาญในการเล่าเรื่องภาษาไทยและลาว"},
                    {"role": "user", "content": prompt}
                ],
                "max_tokens": 500,
                "temperature": 0.7
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers, json=data) as response:
                    result = await response.json()
                    return result["choices"][0]["message"]["content"].strip()
                    
        except Exception as e:
            logger.error(f"OpenRouter narrative generation failed: {e}")
            raise
    
    def _simple_narrative_enhancement(self, text: str) -> str:
        """ปรับปรุงข้อความแบบง่ายๆ ไม่ใช้ AI"""
        
        if not text.strip():
            return text
        
        # เพิ่มคำเชื่อมและปรับโครงสร้าง
        enhanced_text = text.strip()
        
        # เพิ่ม transition phrases ตามสไตล์
        transition_phrases = NarrativeStyles.get_transition_phrases()
        style_phrases = self.current_style.example_phrases
        
        # เพิ่มอารมณ์ถ้าเปิดใช้งาน
        if self.config.add_emotions:
            emotion_enhancers = NarrativeStyles.get_emotion_enhancers()
            # เลือกอารมณ์แบบสุ่มตามสไตล์
            if self.config.style == "dramatic":
                enhanced_text = f"ในช่วงเวลานั้น {enhanced_text}"
            elif self.config.style == "casual":
                enhanced_text = f"แล้วก็ {enhanced_text}"
            elif self.config.style == "adventure":
                enhanced_text = f"การผจญภัยดำเนินต่อไป {enhanced_text}"
        
        return enhanced_text
    
    def _post_process_narrative(self, narrative: str) -> str:
        """ปรับแต่ง narrative หลังจากที่ AI สร้างแล้ว"""
        
        if not narrative:
            return narrative
        
        # ตัดช่องว่างและขึ้นบรรทัดใหม่ที่ไม่จำเป็น
        cleaned = narrative.strip()
        
        # ตรวจสอบความยาวตามแนวทาง
        length_guidelines = NarrativeStyles.get_length_guidelines()[self.config.length]
        max_words = length_guidelines["max_words_per_segment"]
        
        words = cleaned.split()
        if len(words) > max_words:
            # ตัดให้สั้นลง
            cleaned = " ".join(words[:max_words]) + "..."
        
        return cleaned
    
    def _enhance_original_text(self, text: str) -> str:
        """ปรับปรุงข้อความเดิมแบบง่ายๆ เมื่อ AI ไม่พร้อมใช้งาน"""
        return self._simple_narrative_enhancement(text)
    
    def _combine_segments_with_narrative(self, segments: List[TranslatedSegment], narrative: str) -> TranslatedSegment:
        """รวม segments หลายอันเป็น segment เดียวพร้อม narrative"""
        
        if not segments:
            raise ValueError("No segments to combine")
        
        # ใช้ segment แรกเป็นฐาน
        base_segment = segments[0]
        
        # คำนวณเวลาเริ่มต้นและสิ้นสุด
        start_time = min(seg.base.start_time for seg in segments)
        end_time = max(seg.base.end_time for seg in segments)
        
        # รวมข้อความต้นฉบับ
        original_texts = [seg.base.text for seg in segments if seg.base.text]
        combined_original = " ".join(original_texts)
        
        # สร้าง segment ใหม่
        from ..workflow_types import SpeakerSegment
        
        new_base = SpeakerSegment(
            segment_id=f"narrative_{base_segment.base.segment_id}",
            speaker=base_segment.base.speaker,
            start_time=start_time,
            end_time=end_time,
            language=base_segment.base.language,
            text=combined_original
        )
        
        new_segment = TranslatedSegment(
            base=new_base,
            translated_text=narrative,
            target_language=base_segment.target_language
        )
        
        return new_segment
    
    def _update_context_memory(self, narrative: str):
        """อัปเดต context memory สำหรับการใช้งานในรอบถัดไป"""
        
        if not narrative:
            return
        
        self.context_memory.append(narrative)
        
        # เก็บเฉพาะ context ล่าสุด
        max_context = 5
        if len(self.context_memory) > max_context:
            self.context_memory = self.context_memory[-max_context:]