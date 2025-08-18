"""
🔧 Model Utilities - ช่วยจัดการโมเดลและป้องกัน unhashable type error
"""

def normalize_model_name(model_param):
    """
    แปลงพารามิเตอร์โมเดลให้เป็น string ที่ใช้งานได้
    
    Args:
        model_param: พารามิเตอร์โมเดลที่อาจเป็น string, dict, list, หรือ type อื่น
        
    Returns:
        str or None: ชื่อโมเดลที่ใช้งานได้ หรือ None ถ้าไม่สามารถแปลงได้
    """
    if model_param is None:
        return None
    
    # ถ้าเป็น string แล้ว
    if isinstance(model_param, str):
        cleaned = model_param.strip()
        return cleaned if cleaned else None
    
    # ถ้าเป็น dict
    if isinstance(model_param, dict):
        # ลองหา key ที่เป็นชื่อโมเดล
        for key in ['name', 'model_name', 'model', 'value']:
            if key in model_param:
                return normalize_model_name(model_param[key])
        
        # ถ้าไม่เจอ key ที่คาดหวัง ลองใช้ค่าแรก
        if model_param:
            first_value = next(iter(model_param.values()))
            return normalize_model_name(first_value)
        
        return None
    
    # ถ้าเป็น list
    if isinstance(model_param, list):
        if len(model_param) > 0:
            return normalize_model_name(model_param[0])
        return None
    
    # type อื่นๆ ลองแปลงเป็น string
    try:
        result = str(model_param).strip()
        return result if result else None
    except:
        return None

def validate_model_exists(model_name, available_models):
    """
    ตรวจสอบว่าโมเดลมีอยู่จริงหรือไม่
    
    Args:
        model_name: ชื่อโมเดลที่ต้องการตรวจสอบ
        available_models: รายการโมเดลที่มีอยู่
        
    Returns:
        tuple: (model_name, exists)
    """
    if not model_name:
        return None, False
    
    if not available_models:
        return model_name, False
    
    return model_name, model_name in available_models

def safe_model_processing(model_param, available_models, fallback_model=None):
    """
    ประมวลผลโมเดลอย่างปลอดภัย
    
    Args:
        model_param: พารามิเตอร์โมเดล
        available_models: รายการโมเดลที่มีอยู่
        fallback_model: โมเดลสำรอง
        
    Returns:
        tuple: (model_name, error_message)
    """
    # ขั้นตอนที่ 1: Normalize โมเดล
    normalized_model = normalize_model_name(model_param)
    
    if not normalized_model:
        if fallback_model:
            return fallback_model, f"Invalid model parameter, using fallback: {fallback_model}"
        else:
            return None, "Invalid model parameter and no fallback available"
    
    # ขั้นตอนที่ 2: ตรวจสอบว่ามีอยู่หรือไม่
    model_name, exists = validate_model_exists(normalized_model, available_models)
    
    if exists:
        return model_name, None
    else:
        if fallback_model:
            return fallback_model, f"Model '{model_name}' not found, using fallback: {fallback_model}"
        else:
            return None, f"Model '{model_name}' not found and no fallback available"
