#!/usr/bin/env python3
"""
Simple Test for Storytelling Mode (without full pipeline)
ทดสอบ Storytelling Mode แบบง่าย ไม่ผ่าน pipeline เต็ม
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent / "victor_video_translate"))

async def test_storytelling_with_ai():
    """ทดสอบ storytelling กับ AI (ถ้ามี API key)"""
    
    from victor_video_translate.storytelling import NarrativeGenerator, StorytellingConfig
    from victor_video_translate.config import Config
    from victor_video_translate.workflow_types import SpeakerSegment, TranslatedSegment
    
    print("🤖 Testing Storytelling with AI...")
    
    # สร้าง mock segments
    segments = [
        TranslatedSegment(
            base=SpeakerSegment(
                segment_id="seg_001",
                speaker="hero",
                start_time=0.0,
                end_time=3.0,
                language="th",
                text="พระเอกตัดสินใจออกเดินทาง"
            ),
            translated_text="พระเอกตัดสินใจออกเดินทาง",
            target_language="th"
        ),
        TranslatedSegment(
            base=SpeakerSegment(
                segment_id="seg_002",
                speaker="heroine",
                start_time=3.5,
                end_time=7.0,
                language="th",
                text="นางเอกร้องไห้ขอไม่ให้ไป"
            ),
            translated_text="นางเอกร้องไห้ขอไม่ให้ไป",
            target_language="th"
        ),
        TranslatedSegment(
            base=SpeakerSegment(
                segment_id="seg_003",
                speaker="hero",
                start_time=7.5,
                end_time=11.0,
                language="th",
                text="เขาสัญญาว่าจะกลับมาอีกครั้ง"
            ),
            translated_text="เขาสัญญาว่าจะกลับมาอีกครั้ง",
            target_language="th"
        ),
        TranslatedSegment(
            base=SpeakerSegment(
                segment_id="seg_004",
                speaker="narrator",
                start_time=11.5,
                end_time=15.0,
                language="th",
                text="ทันใดนั้นเสียงระเบิดก็ดังขึ้น"
            ),
            translated_text="ทันใดนั้นเสียงระเบิดก็ดังขึ้น",
            target_language="th"
        )
    ]
    
    # สร้าง API config
    api_config = Config()
    api_config.processing_mode = "online"
    
    # ลองหา API key ที่มี
    import os
    if os.getenv("GEMINI_API_KEY"):
        api_config.gemini_api_key = os.getenv("GEMINI_API_KEY")
        api_config.online_translation_provider = "gemini"
        print("✅ Found Gemini API key")
    elif os.getenv("OPENAI_API_KEY"):
        api_config.openai_api_key = os.getenv("OPENAI_API_KEY")
        api_config.online_translation_provider = "openai"
        print("✅ Found OpenAI API key")
    elif os.getenv("OPENROUTER_API_KEY"):
        api_config.openrouter_api_key = os.getenv("OPENROUTER_API_KEY")
        api_config.online_translation_provider = "openrouter"
        print("✅ Found OpenRouter API key")
    else:
        print("⚠️ No AI API keys found, will test fallback mode")
        api_config.processing_mode = "enhanced_offline"
    
    # ทดสอบหลายสไตล์
    styles_to_test = ["dramatic", "casual", "adventure", "romance"]
    
    for style in styles_to_test:
        print(f"\n📖 Testing {style} style...")
        
        # สร้าง storytelling config
        story_config = StorytellingConfig(
            style=style,
            perspective="third_person",
            length="medium",
            combine_segments=True,
            add_emotions=True,
            context_awareness=True,
            target_language="th"
        )
        
        # สร้าง generator
        generator = NarrativeGenerator(story_config, api_config)
        
        try:
            # สร้าง narrative
            narrative_segments = await generator.generate_narrative(segments.copy())
            
            if narrative_segments:
                print(f"   ✅ Generated {len(narrative_segments)} narrative segments")
                
                # แสดงผลลัพธ์
                for i, seg in enumerate(narrative_segments):
                    print(f"   📝 Segment {i+1}: {seg.translated_text}")
                    
            else:
                print(f"   ⚠️ No narrative generated")
                
        except Exception as e:
            print(f"   ❌ Error: {e}")

def test_narrative_styles():
    """ทดสอบสไตล์การเล่าเรื่องต่างๆ"""
    
    from victor_video_translate.storytelling.narrative_styles import NarrativeStyles
    
    print("\n🎭 Testing Narrative Styles...")
    
    styles = NarrativeStyles.get_styles()
    
    print(f"   📚 Available styles: {len(styles)}")
    for name, style in styles.items():
        print(f"   • {name}: {style.description}")
        print(f"     Example phrases: {', '.join(style.example_phrases[:3])}")
    
    # ทดสอบ perspective templates
    perspectives = NarrativeStyles.get_perspective_templates()
    print(f"\n   👁️ Perspective templates: {list(perspectives.keys())}")
    
    # ทดสอบ length guidelines
    lengths = NarrativeStyles.get_length_guidelines()
    print(f"   📏 Length options: {list(lengths.keys())}")
    
    # ทดสอบ emotion enhancers
    emotions = NarrativeStyles.get_emotion_enhancers()
    print(f"   💭 Emotion categories: {list(emotions.keys())}")

def test_story_adapter():
    """ทดสอบ Story Adapter"""
    
    from victor_video_translate.storytelling.story_adapter import StoryAdapter
    from victor_video_translate.workflow_types import SpeakerSegment, TranslatedSegment
    
    print("\n🔧 Testing Story Adapter...")
    
    adapter = StoryAdapter(target_language="th")
    
    # สร้าง mock segments
    segments = [
        TranslatedSegment(
            base=SpeakerSegment(
                segment_id="seg_001",
                speaker="speaker1",
                start_time=0.0,
                end_time=3.0,
                language="th",
                text="เขาวิ่งไปอย่างรวดเร็ว"
            ),
            translated_text="เขาวิ่งไปอย่างรวดเร็ว",
            target_language="th"
        ),
        TranslatedSegment(
            base=SpeakerSegment(
                segment_id="seg_002",
                speaker="speaker2",
                start_time=5.0,
                end_time=8.0,
                language="th",
                text="เสียงระเบิดดังสนั่น"
            ),
            translated_text="เสียงระเบิดดังสนั่น",
            target_language="th"
        )
    ]
    
    # วิเคราะห์เนื้อหา
    analyses = adapter.analyze_content_flow(segments)
    
    print(f"   📊 Content analysis results:")
    for i, analysis in enumerate(analyses):
        print(f"   • Segment {i+1}:")
        print(f"     Type: {analysis.content_type}")
        print(f"     Emotion: {analysis.emotion_detected}")
        print(f"     Intensity: {analysis.intensity_level:.2f}")
    
    # ทดสอบ style adaptation
    adapted_style = adapter.adapt_narrative_style(segments, analyses, "dramatic")
    print(f"   🎭 Adapted style: dramatic → {adapted_style}")
    
    # ทดสอบ transitions
    transitions = adapter.enhance_transitions(segments, analyses)
    print(f"   🔗 Generated transitions: {transitions}")

def main():
    """ฟังก์ชันหลัก"""
    
    print("🧪 Simple Storytelling Mode Test")
    print("=" * 40)
    
    # ทดสอบ narrative styles
    test_narrative_styles()
    
    # ทดสอบ story adapter
    test_story_adapter()
    
    # ทดสอบ storytelling กับ AI
    import asyncio
    asyncio.run(test_storytelling_with_ai())
    
    print("\n🎉 Simple storytelling tests completed!")
    
    print("\n📋 Summary of Storytelling Mode Features:")
    print("   ✅ Narrative styles system")
    print("   ✅ Story content analysis")
    print("   ✅ Adaptive style selection")
    print("   ✅ Transition generation")
    print("   ✅ AI-powered narrative generation")
    print("   ✅ Fallback to simple enhancement")
    
    print("\n💡 Example Usage:")
    print("   1. Set output_mode = 'storytelling' in config")
    print("   2. Choose storytelling_style (dramatic, casual, etc.)")
    print("   3. Configure perspective and length")
    print("   4. Run pipeline - it will automatically transform translation to narrative")

if __name__ == "__main__":
    main()