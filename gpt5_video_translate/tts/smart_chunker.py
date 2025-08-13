"""Smart text chunking system for TTS processing"""
from typing import List, Tuple
import re
import json
from pathlib import Path


class SmartTextChunker:
    """Smart text chunker that respects sentence boundaries and TTS limits"""
    
    def __init__(self, config_path: str = None):
        if config_path:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
        else:
            # Default config
            config = {
                "tts_chunk_size": 3000,
                "edge_tts_limits": {
                    "max_text_length": 10000
                }
            }
        
        self.max_chunk_size = config.get("tts_chunk_size", 3000)
        self.absolute_max = config.get("edge_tts_limits", {}).get("max_text_length", 10000)
        
        # Sentence boundary patterns for different languages
        self.sentence_patterns = {
            'default': r'[.!?]+\s+',
            'thai': r'[.!?๚๛]+\s*',
            'lao': r'[.!?ຯ]+\s*',
            'chinese': r'[。！？]+\s*',
            'japanese': r'[。！？]+\s*'
        }
    
    def smart_chunk_text(self, text: str, language: str = 'default', max_chunk_size: int = None) -> List[str]:
        """แบ่งข้อความอย่างชาญฉลาด เพื่อไม่ให้เกินขีดจำกัดของ TTS"""
        if not text or not text.strip():
            return []
        
        chunk_size = max_chunk_size or self.max_chunk_size
        
        # If text is short enough, return as is
        if len(text) <= chunk_size:
            return [text.strip()]
        
        # Get appropriate sentence pattern
        pattern = self.sentence_patterns.get(language, self.sentence_patterns['default'])
        
        # Split by sentences
        sentences = re.split(pattern, text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            # If single sentence is too long, split by clauses/phrases
            if len(sentence) > chunk_size:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                    current_chunk = ""
                
                # Split long sentence by commas or other delimiters
                sub_chunks = self._split_long_sentence(sentence, chunk_size)
                chunks.extend(sub_chunks)
                continue
            
            # Check if adding this sentence would exceed chunk size
            potential_chunk = current_chunk + (" " if current_chunk else "") + sentence
            
            if len(potential_chunk) <= chunk_size:
                current_chunk = potential_chunk
            else:
                # Save current chunk and start new one
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence
        
        # Don't forget the last chunk
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        # Final safety check - split any chunks that are still too long
        final_chunks = []
        for chunk in chunks:
            if len(chunk) <= self.absolute_max:
                final_chunks.append(chunk)
            else:
                # Force split if still too long
                final_chunks.extend(self._force_split(chunk, self.absolute_max))
        
        return final_chunks
    
    def _split_long_sentence(self, sentence: str, max_size: int) -> List[str]:
        """Split a long sentence by clauses, commas, or other natural breaks"""
        # Try splitting by various delimiters
        delimiters = [', ', '; ', ' - ', ' และ ', ' หรือ ', ' แต่ ', ' เพราะ ', ' ដែល ', ' ແລະ ', ' ຫຼື ']
        
        for delimiter in delimiters:
            if delimiter in sentence:
                parts = sentence.split(delimiter)
                if len(parts) > 1:
                    chunks = []
                    current = ""
                    
                    for i, part in enumerate(parts):
                        test_chunk = current + (delimiter if current else "") + part
                        
                        if len(test_chunk) <= max_size:
                            current = test_chunk
                        else:
                            if current:
                                chunks.append(current.strip())
                            current = part
                    
                    if current:
                        chunks.append(current.strip())
                    
                    return chunks
        
        # If no natural breaks found, force split
        return self._force_split(sentence, max_size)
    
    def _force_split(self, text: str, max_size: int) -> List[str]:
        """Force split text when no natural boundaries are found"""
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + max_size
            
            if end >= len(text):
                chunks.append(text[start:].strip())
                break
            
            # Try to find a space near the end to avoid cutting words
            space_pos = text.rfind(' ', start, end)
            if space_pos > start:
                end = space_pos
            
            chunks.append(text[start:end].strip())
            start = end + (1 if text[end:end+1] == ' ' else 0)
        
        return [chunk for chunk in chunks if chunk]
    
    def estimate_tts_time(self, chunks: List[str]) -> Tuple[float, dict]:
        """Estimate TTS processing time and provide statistics"""
        total_chars = sum(len(chunk) for chunk in chunks)
        total_chunks = len(chunks)
        
        # Rough estimates (adjust based on your TTS performance)
        chars_per_second = 50  # Adjust based on your TTS speed
        overhead_per_chunk = 2  # Seconds of overhead per chunk
        
        estimated_time = (total_chars / chars_per_second) + (total_chunks * overhead_per_chunk)
        
        stats = {
            "total_chunks": total_chunks,
            "total_characters": total_chars,
            "avg_chunk_size": total_chars / max(1, total_chunks),
            "estimated_time_seconds": estimated_time,
            "estimated_time_minutes": estimated_time / 60
        }
        
        return estimated_time, stats


def test_chunker():
    """Test the chunker with sample text"""
    chunker = SmartTextChunker()
    
    # Test with long Thai text
    long_text = """
    นี่คือการทดสอบระบบแบ่งข้อความที่ยาวมาก เพื่อให้แน่ใจว่าระบบสามารถจัดการกับข้อความที่ยาวได้อย่างมีประสิทธิภาพ 
    ระบบจะแบ่งข้อความตามขอบเขตของประโยค และจะพยายามรักษาความหมายของข้อความให้ครบถ้วน 
    การแบ่งข้อความอย่างชาญฉลาดนี้จะช่วยให้ระบบ TTS ทำงานได้ดีขึ้น และลดปัญหาในการประมวลผล
    """ * 10  # Make it very long
    
    chunks = chunker.smart_chunk_text(long_text, language='thai', max_chunk_size=200)
    time_est, stats = chunker.estimate_tts_time(chunks)
    
    print(f"Generated {len(chunks)} chunks")
    print(f"Stats: {stats}")
    for i, chunk in enumerate(chunks[:3]):  # Show first 3 chunks
        print(f"Chunk {i+1}: {chunk[:100]}...")


if __name__ == "__main__":
    test_chunker()
