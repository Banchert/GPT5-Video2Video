"""
Story Adapter - ปรับแต่งการเล่าเรื่องให้เหมาะสมกับเนื้อหาและบริบท
"""

from typing import List, Dict, Optional, Tuple
import re
import json
from dataclasses import dataclass

from ..workflow_types import TranslatedSegment
from ..utils.logger import get_logger
from .narrative_styles import NarrativeStyles

logger = get_logger(__name__)

@dataclass
class ContentAnalysis:
    """ผลการวิเคราะห์เนื้อหา"""
    content_type: str  # dialogue|action|description|music|effects
    emotion_detected: str  # happy|sad|angry|excited|neutral|etc
    scene_change: bool  # มีการเปลี่ยน scene หรือไม่
    speaker_count: int  # จำนวนผู้พูด
    intensity_level: float  # ระดับความเข้มข้น 0.0-1.0

class StoryAdapter:
    """ปรับแต่งการเล่าเรื่องให้เหมาะสมกับเนื้อหา"""
    
    def __init__(self, target_language: str = "th"):
        self.target_language = target_language
        self.content_patterns = self._load_content_patterns()
        self.emotion_keywords = self._load_emotion_keywords()
        
    def analyze_content_flow(self, segments: List[TranslatedSegment]) -> List[ContentAnalysis]:
        """วิเคราะห์การไหลของเนื้อหา"""
        
        analyses = []
        
        for i, segment in enumerate(segments):
            analysis = ContentAnalysis(
                content_type=self._detect_content_type(segment),
                emotion_detected=self._detect_emotion(segment),
                scene_change=self._detect_scene_change(segment, segments[i-1] if i > 0 else None),
                speaker_count=self._count_speakers(segment),
                intensity_level=self._calculate_intensity(segment)
            )
            analyses.append(analysis)
        
        return analyses
    
    def adapt_narrative_style(self, segments: List[TranslatedSegment], 
                            analyses: List[ContentAnalysis],
                            base_style: str) -> str:
        """ปรับสไตล์การเล่าเรื่องตามเนื้อหา"""
        
        if not analyses:
            return base_style
        
        # วิเคราะห์แนวโน้มของเนื้อหาทั้งหมด
        content_trends = self._analyze_content_trends(analyses)
        
        # เลือกสไตล์ที่เหมาะสม
        adapted_style = self._select_adaptive_style(content_trends, base_style)
        
        logger.info(f"Adapted narrative style from {base_style} to {adapted_style}")
        return adapted_style
    
    def enhance_transitions(self, segments: List[TranslatedSegment], 
                          analyses: List[ContentAnalysis]) -> List[str]:
        """เพิ่ม transition phrases ที่เหมาะสมระหว่าง segments"""
        
        transitions = []
        
        for i in range(len(segments)):
            if i == 0:
                transitions.append("")  # ไม่มี transition สำหรับ segment แรก
                continue
            
            current = analyses[i]
            previous = analyses[i-1]
            
            transition = self._generate_transition(previous, current, i)
            transitions.append(transition)
        
        return transitions
    
    def _detect_content_type(self, segment: TranslatedSegment) -> str:
        """ตรวจหาประเภทของเนื้อหา"""
        
        text = segment.translated_text.lower() if segment.translated_text else ""
        
        # ตรวจสอบ patterns ต่างๆ
        for content_type, patterns in self.content_patterns.items():
            for pattern in patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    return content_type
        
        # Default: dialogue ถ้าไม่พบ pattern อื่น
        return "dialogue"
    
    def _detect_emotion(self, segment: TranslatedSegment) -> str:
        """ตรวจหาอารมณ์ในเนื้อหา"""
        
        text = segment.translated_text.lower() if segment.translated_text else ""
        
        emotion_scores = {}
        
        # คำนวณคะแนนอารมณ์
        for emotion, keywords in self.emotion_keywords.items():
            score = 0
            for keyword in keywords:
                score += text.count(keyword.lower())
            emotion_scores[emotion] = score
        
        # เลือกอารมณ์ที่มีคะแนนสูงสุด
        if any(score > 0 for score in emotion_scores.values()):
            return max(emotion_scores.items(), key=lambda x: x[1])[0]
        
        return "neutral"
    
    def _detect_scene_change(self, current: TranslatedSegment, 
                           previous: Optional[TranslatedSegment]) -> bool:
        """ตรวจหาการเปลี่ยน scene"""
        
        if not previous:
            return False
        
        # ตรวจสอบช่วงเงียบระหว่าง segments
        gap = current.base.start_time - previous.base.end_time
        if gap > 2.0:  # เงียบมากกว่า 2 วินาที
            return True
        
        # ตรวจสอบคำที่บ่งบอกการเปลี่ยน scene
        scene_change_keywords = [
            "ที่อื่น", "ต่อมา", "ภายหลัง", "ตอนนั้น", "ในขณะเดียวกัน",
            "ทันใดนั้น", "เมื่อครู่", "ขณะนั้น"
        ]
        
        text = current.translated_text.lower() if current.translated_text else ""
        for keyword in scene_change_keywords:
            if keyword in text:
                return True
        
        return False
    
    def _count_speakers(self, segment: TranslatedSegment) -> int:
        """นับจำนวนผู้พูดในส่วนนี้"""
        
        # ใช้ข้อมูลจาก speaker_id ถ้ามี
        if hasattr(segment.base, 'speaker') and segment.base.speaker:
            return 1
        
        # ตรวจสอบจากเนื้อหา - หาเครื่องหมายบทสนทนา
        text = segment.translated_text if segment.translated_text else ""
        
        # นับเครื่องหมายคำพูด
        quote_count = text.count('"') + text.count("'") + text.count("«") + text.count("»")
        
        # ประมาณจำนวนผู้พูด
        if quote_count >= 4:  # มีการสนทนาไปมา
            return 2
        elif quote_count >= 2:  # มีคนพูดคนเดียว
            return 1
        
        return 0  # ไม่ใช่บทสนทนา
    
    def _calculate_intensity(self, segment: TranslatedSegment) -> float:
        """คำนวณระดับความเข้มข้นของเนื้อหา"""
        
        text = segment.translated_text.lower() if segment.translated_text else ""
        
        # คำที่บ่งบอกความเข้มข้นสูง
        high_intensity_words = [
            "ตะโกน", "กรีดร้อง", "วิ่ง", "หนี", "ต่อสู้", "ระเบิด", "ไฟ", 
            "เลือด", "ตาย", "อันตราย", "ตกใจ", "ตื่นเต้น", "โกรธ", "เศร้า"
        ]
        
        # คำที่บ่งบอกความเข้มข้นต่ำ
        low_intensity_words = [
            "เงียบ", "สงบ", "นอน", "นั่ง", "เดิน", "ฟัง", "ดู", "คิด", "จำ"
        ]
        
        high_count = sum(1 for word in high_intensity_words if word in text)
        low_count = sum(1 for word in low_intensity_words if word in text)
        
        # คำนวณคะแนนความเข้มข้น
        if high_count + low_count == 0:
            return 0.5  # กลางๆ
        
        intensity = high_count / (high_count + low_count)
        return max(0.0, min(1.0, intensity))
    
    def _analyze_content_trends(self, analyses: List[ContentAnalysis]) -> Dict:
        """วิเคราะห์แนวโน้มของเนื้อหาทั้งหมด"""
        
        if not analyses:
            return {}
        
        # นับประเภทเนื้อหา
        content_types = {}
        emotions = {}
        total_intensity = 0
        scene_changes = 0
        
        for analysis in analyses:
            content_types[analysis.content_type] = content_types.get(analysis.content_type, 0) + 1
            emotions[analysis.emotion_detected] = emotions.get(analysis.emotion_detected, 0) + 1
            total_intensity += analysis.intensity_level
            if analysis.scene_change:
                scene_changes += 1
        
        # หาแนวโน้มหลัก
        dominant_content = max(content_types.items(), key=lambda x: x[1])[0] if content_types else "dialogue"
        dominant_emotion = max(emotions.items(), key=lambda x: x[1])[0] if emotions else "neutral"
        avg_intensity = total_intensity / len(analyses)
        
        return {
            "dominant_content": dominant_content,
            "dominant_emotion": dominant_emotion,
            "average_intensity": avg_intensity,
            "scene_changes": scene_changes,
            "total_segments": len(analyses),
            "content_distribution": content_types,
            "emotion_distribution": emotions
        }
    
    def _select_adaptive_style(self, trends: Dict, base_style: str) -> str:
        """เลือกสไตล์ที่เหมาะสมตามแนวโน้มเนื้อหา"""
        
        if not trends:
            return base_style
        
        dominant_content = trends.get("dominant_content", "dialogue")
        dominant_emotion = trends.get("dominant_emotion", "neutral")
        avg_intensity = trends.get("average_intensity", 0.5)
        
        # กฎการปรับสไตล์
        if dominant_content == "action" and avg_intensity > 0.7:
            return "adventure"
        elif dominant_emotion in ["happy", "excited"] and avg_intensity > 0.6:
            return "comedy"
        elif dominant_emotion in ["sad", "angry"] and avg_intensity > 0.6:
            return "dramatic"
        elif dominant_content == "description" and avg_intensity < 0.4:
            return "documentary"
        elif dominant_emotion in ["love", "romantic"]:
            return "romance"
        
        # ใช้สไตล์เดิมถ้าไม่มีเงื่อนไขที่ชัดเจน
        return base_style
    
    def _generate_transition(self, previous: ContentAnalysis, 
                           current: ContentAnalysis, position: int) -> str:
        """สร้าง transition phrase ระหว่าง segments"""
        
        transition_phrases = NarrativeStyles.get_transition_phrases()
        
        # เลือก transition ตามบริบท
        if current.scene_change:
            return "ในขณะนั้น"
        elif current.emotion_detected != previous.emotion_detected:
            if current.emotion_detected in ["happy", "excited"]:
                return "อย่างไรก็ตาม"
            elif current.emotion_detected in ["sad", "angry"]:
                return "แต่แล้ว"
        elif current.intensity_level > previous.intensity_level + 0.3:
            return "ทันใดนั้น"
        elif current.intensity_level < previous.intensity_level - 0.3:
            return "จากนั้น"
        
        # Default transitions
        if position % 3 == 1:
            return "ต่อมา"
        elif position % 3 == 2:
            return "หลังจากนั้น"
        else:
            return ""
    
    def _load_content_patterns(self) -> Dict[str, List[str]]:
        """โหลด patterns สำหรับตรวจหาประเภทเนื้อหา"""
        
        return {
            "dialogue": [
                r'"[^"]*"', r"'[^']*'", r'พูด', r'บอก', r'ถาม', r'ตอบ', r'เรียก'
            ],
            "action": [
                r'วิ่ง', r'กระโดด', r'ต่อสู้', r'ตี', r'เตะ', r'โจมตี', r'หนี', r'ไล่',
                r'ขับ', r'ขี่', r'บิน', r'เดิน', r'วิ่ง'
            ],
            "description": [
                r'สวย', r'งาม', r'ใหญ่', r'เล็ก', r'สูง', r'ต่ำ', r'ดูเหมือน', 
                r'เป็น', r'คือ', r'มี', r'อยู่'
            ],
            "music": [
                r'เพลง', r'ดนตรี', r'เสียง', r'ดัง', r'ร้อง', r'เล่น', r'บรรเลง'
            ],
            "effects": [
                r'เสียงดัง', r'ระเบิด', r'ปัง', r'บูม', r'แตก', r'ทำลาย', r'พัง'
            ]
        }
    
    def _load_emotion_keywords(self) -> Dict[str, List[str]]:
        """โหลดคำสำคัญสำหรับตรวจหาอารมณ์"""
        
        return {
            "happy": [
                "ดีใจ", "มีความสุข", "ยินดี", "ร่าเริง", "สนุก", "หัวเราะ", "ยิ้ม"
            ],
            "sad": [
                "เศร้า", "เสียใจ", "ผิดหวัง", "หดหู่", "ร้องไห้", "น้ำตา", "เศร้าโศก"
            ],
            "angry": [
                "โกรธ", "ฉุนเฉียว", "รำคาญ", "มุ่งร้าย", "เดือดดาล", "ตะโกน", "ด่า"
            ],
            "excited": [
                "ตื่นเต้น", "ใจเต้นแรง", "ตื่นตา", "น่าทึ่ง", "วิเศษ", "ฮือฮา"
            ],
            "fear": [
                "กลัว", "หวาดกลัว", "ตื่นกลัว", "วิตก", "ครั่นคร้าม", "สั่น", "หนี"
            ],
            "love": [
                "รัก", "หลงใหล", "ชื่นชม", "ผูกพัน", "อบอุ่น", "หวาน", "โรแมนติก"
            ],
            "surprise": [
                "แปลกใจ", "ตกใจ", "ประหลาดใจ", "งงงวย", "ตะลึง", "ไม่คาดคิด"
            ]
        }