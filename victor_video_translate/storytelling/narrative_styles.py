"""
Narrative Styles for Storytelling Mode
สไตล์การเล่าเรื่องต่างๆ สำหรับโหมด Storytelling
"""

from typing import Dict, List
from dataclasses import dataclass

@dataclass
class NarrativeStyle:
    """คลาสสำหรับกำหนดสไตล์การเล่าเรื่อง"""
    name: str
    description: str
    tone: str
    vocabulary_level: str
    sentence_structure: str
    emotional_intensity: str
    pacing: str
    example_phrases: List[str]

class NarrativeStyles:
    """คลังสไตล์การเล่าเรื่องสำหรับภาษาไทยและลาว"""
    
    @staticmethod
    def get_styles() -> Dict[str, NarrativeStyle]:
        return {
            "dramatic": NarrativeStyle(
                name="dramatic",
                description="การเล่าเรื่องแบบดราม่า เน้นอารมณ์และความตื่นเต้น",
                tone="เข้มข้น น่าติดตาม",
                vocabulary_level="กลาง-สูง",
                sentence_structure="ประโยคยาว มีจังหวะ",
                emotional_intensity="สูง",
                pacing="เร็ว-กลาง",
                example_phrases=[
                    "ทันใดนั้น...", "ไม่คาดคิดว่า...", "ในขณะที่...", 
                    "ชะตากรรมเปลี่ยนไป...", "หัวใจเต้นแรง...", "ไม่อาจเชื่อได้..."
                ]
            ),
            
            "casual": NarrativeStyle(
                name="casual",
                description="การเล่าเรื่องแบบสบายๆ เหมือนคุยกับเพื่อน",
                tone="เป็นกันเอง สบายๆ",
                vocabulary_level="กลาง",
                sentence_structure="ประโยคสั้น-กลาง",
                emotional_intensity="กลาง",
                pacing="กลาง",
                example_phrases=[
                    "แล้วก็...", "ตอนนั้น...", "เขาเลย...", 
                    "ที่จริงแล้ว...", "ปรากฏว่า...", "สุดท้าย..."
                ]
            ),
            
            "documentary": NarrativeStyle(
                name="documentary",
                description="การเล่าเรื่องแบบสารคดี เน้นข้อเท็จจริงและความเป็นกลาง",
                tone="เป็นทางการ เป็นกลาง",
                vocabulary_level="สูง",
                sentence_structure="ประโยคยาว มีรายละเอียด",
                emotional_intensity="ต่ำ-กลาง",
                pacing="ช้า-กลาง",
                example_phrases=[
                    "จากหลักฐานแสดงให้เห็นว่า...", "ตามที่ปรากฏ...", 
                    "ข้อมูลระบุว่า...", "การศึกษาพบว่า...", "ผลการวิเคราะห์..."
                ]
            ),
            
            "adventure": NarrativeStyle(
                name="adventure",
                description="การเล่าเรื่องแบบผจญภัย เน้นการกระทำและความตื่นเต้น",
                tone="ตื่นเต้น ผจญภัย",
                vocabulary_level="กลาง",
                sentence_structure="ประโยคสั้น รวดเร็ว",
                emotional_intensity="สูง",
                pacing="เร็ว",
                example_phrases=[
                    "การผจญภัยเริ่มต้น...", "พุ่งตัวไปข้างหน้า...", 
                    "วิ่งหนีอันตราย...", "ต่อสู้อย่างกล้าหาญ...", "ชัยชนะใกล้ถึง..."
                ]
            ),
            
            "romance": NarrativeStyle(
                name="romance",
                description="การเล่าเรื่องแบบโรแมนติก เน้นความรู้สึกและอารมณ์",
                tone="อ่อนโยน โรแมนติก",
                vocabulary_level="กลาง",
                sentence_structure="ประโยคกลาง มีจังหวะ",
                emotional_intensity="กลาง-สูง",
                pacing="ช้า-กลาง",
                example_phrases=[
                    "หัวใจเต้นแรง...", "ความรู้สึกลึกๆ...", 
                    "แววตาที่อ่อนโยน...", "รอยยิ้มที่หวาน...", "ความรักที่แท้จริง..."
                ]
            ),
            
            "comedy": NarrativeStyle(
                name="comedy",
                description="การเล่าเรื่องแบบตลก เน้นความสนุกและอารมณ์ดี",
                tone="สนุกสนาน ตลก",
                vocabulary_level="กลาง",
                sentence_structure="ประโยคสั้น-กลาง",
                emotional_intensity="กลาง",
                pacing="เร็ว",
                example_phrases=[
                    "เรื่องแปลกๆ เกิดขึ้น...", "ไม่คิดว่าจะ...", 
                    "สถานการณ์ตลกๆ...", "ทุกคนหัวเราะ...", "เหตุการณ์วุ่นวาย..."
                ]
            )
        }
    
    @staticmethod
    def get_perspective_templates() -> Dict[str, Dict[str, str]]:
        """เทมเพลตสำหรับมุมมองการเล่าเรื่องต่างๆ"""
        return {
            "first_person": {
                "th": "ฉัน/ผม/ข้าพเจ้า",
                "lo": "ຂ້ອຍ/ຂ້າພະເຈົ້າ",
                "en": "I/me/my"
            },
            "third_person": {
                "th": "เขา/เธอ/พวกเขา",
                "lo": "ລາວ/ນາງ/ພວກລາວ", 
                "en": "he/she/they"
            },
            "narrator": {
                "th": "ผู้เล่า/บรรยาย",
                "lo": "ຜູ້ບັນຍາຍ",
                "en": "narrator/storyteller"
            }
        }
    
    @staticmethod
    def get_length_guidelines() -> Dict[str, Dict[str, any]]:
        """แนวทางสำหรับความยาวของการเล่าเรื่อง"""
        return {
            "short": {
                "max_words_per_segment": 30,
                "combine_segments": 2,
                "detail_level": "minimal",
                "description": "เล่าเรื่องสั้นๆ กระชับ"
            },
            "medium": {
                "max_words_per_segment": 60,
                "combine_segments": 3,
                "detail_level": "moderate",
                "description": "เล่าเรื่องปานกลาง มีรายละเอียดพอสมควร"
            },
            "long": {
                "max_words_per_segment": 100,
                "combine_segments": 4,
                "detail_level": "detailed",
                "description": "เล่าเรื่องยาว มีรายละเอียดมาก"
            },
            "detailed": {
                "max_words_per_segment": 150,
                "combine_segments": 5,
                "detail_level": "extensive",
                "description": "เล่าเรื่องแบบละเอียดมาก มีบรรยากาศ"
            }
        }
    
    @staticmethod
    def get_emotion_enhancers() -> Dict[str, List[str]]:
        """คำและวลีที่เพิ่มอารมณ์ให้กับการเล่าเรื่อง"""
        return {
            "excitement": [
                "ตื่นเต้น", "ใจเต้นแรง", "ตื่นตา", "น่าทึ่ง", "วิเศษ"
            ],
            "suspense": [
                "ลึกลับ", "น่าสงสัย", "ไม่แน่ใจ", "ระแวง", "คาดไม่ถึง"
            ],
            "sadness": [
                "เศร้า", "เสียใจ", "ผิดหวัง", "หดหู่", "เศร้าโศก"
            ],
            "happiness": [
                "ดีใจ", "มีความสุข", "ร่าเริง", "ยินดี", "สนุกสนาน"
            ],
            "fear": [
                "กลัว", "หวาดกลัว", "ตื่นกลัว", "วิตก", "ครั่นคร้าม"
            ],
            "anger": [
                "โกรธ", "ฉุนเฉียว", "รำคาญ", "มุ่งร้าย", "เดือดดาล"
            ],
            "love": [
                "รัก", "หลงใหล", "ชื่นชม", "ผูกพัน", "อบอุ่น"
            ],
            "surprise": [
                "แปลกใจ", "ตกใจ", "ประหลาดใจ", "งงงวย", "ตะลึง"
            ]
        }
    
    @staticmethod
    def get_transition_phrases() -> Dict[str, List[str]]:
        """วลีเชื่อมต่อสำหรับการเล่าเรื่อง"""
        return {
            "sequence": [
                "จากนั้น", "ต่อมา", "ตอนต่อไป", "หลังจากนั้น", "ในที่สุด"
            ],
            "contrast": [
                "แต่", "อย่างไรก็ตาม", "ในขณะที่", "ตรงกันข้าม", "แตกต่างจากที่คิด"
            ],
            "emphasis": [
                "ที่สำคัญคือ", "โดยเฉพาะ", "น่าสังเกตว่า", "ที่น่าสนใจ", "อย่างยิ่ง"
            ],
            "time": [
                "ทันใดนั้น", "ในขณะนั้น", "ตอนนั้น", "ช่วงเวลานั้น", "ขณะที่"
            ],
            "cause_effect": [
                "เพราะฉะนั้น", "ด้วยเหตุนี้", "จึงทำให้", "ส่งผลให้", "เนื่องจาก"
            ]
        }