from pathlib import Path
import sys
import os

# Ensure project root is importable when running from scripts/
sys.path.append(str(Path(__file__).resolve().parents[1]))

from dotenv import load_dotenv
load_dotenv()

from gpt5_video_translate.translation.offline_nllb import translate_nllb


def main():
    # Try read input text from temp file; fallback to hardcoded sample
    input_path = Path(".temp/transcribe_test/results/thai_local.txt")
    if input_path.exists():
        texts = [input_path.read_text(encoding="utf-8").strip()]
    else:
        texts = [
            "สวัสดีครับ นี่คือการทดสอบการถอดสินภาษาไทย ระบบกวนตรวจจับภาษาไทยได้ถูกต้อง",
        ]

    model_name = "facebook/nllb-200-distilled-600M"
    models_dir = Path(".models")
    device = "cpu"
    batch_size = 8
    hf_token = os.getenv("HUGGINGFACE_TOKEN")  # ใช้จาก .env หากกำหนดไว้

    # TH -> EN
    en = translate_nllb(
        texts=texts,
        target_language="en",
        model_name=model_name,
        models_dir=models_dir,
        device=device,
        batch_size=batch_size,
        hf_token=hf_token,
        source_language="th",
    )
    print("TH->EN:", en)

    # TH -> LO (Lao)
    lo = translate_nllb(
        texts=texts,
        target_language="lo",
        model_name=model_name,
        models_dir=models_dir,
        device=device,
        batch_size=batch_size,
        hf_token=hf_token,
        source_language="th",
    )
    print("TH->LO:", lo)


if __name__ == "__main__":
    main()


