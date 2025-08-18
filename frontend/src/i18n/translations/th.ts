/**
 * Thai Language Translations
 * การแปลภาษาไทย
 */

export const thTranslations = {
  // Navigation & General
  app: {
    title: 'AI Video Content Creator',
    subtitle: 'สร้างคอนเทนต์วิดีโอด้วย AI อัตโนมัติ แปลภาษา สร้างเสียงพากย์ และจัดการคอนเทนต์ครบวงจร',
    createdBy: 'สร้างโดย Victor Sign',
    version: 'เวอร์ชั่น'
  },

  // Language Switcher
  language: {
    switcher: 'เปลี่ยนภาษา',
    thai: 'ไทย',
    lao: 'ลาว',
    english: 'อังกฤษ'
  },

  // Navigation Tabs
  tabs: {
    upload: 'อัปโหลด',
    settings: 'ตั้งค่า',
    trimming: 'ตัดวิดีโอ',
    processing: 'กำลังประมวลผล'
  },

  // File Upload
  upload: {
    title: 'อัปโหลดไฟล์วิดีโอ',
    subtitle: 'เลือกไฟล์วิดีโอที่ต้องการแปลและสร้างเสียงพากย์',
    dragDrop: 'ลากไฟล์มาวางที่นี่ หรือคลิกเพื่อเลือกไฟล์',
    selectFile: 'เลือกไฟล์วิดีโอ',
    supportedFormats: 'รองรับไฟล์: MP4, AVI, MOV, MKV, WEBM',
    maxSize: 'ขนาดไฟล์สูงสุด: 2GB',
    uploading: 'กำลังอัปโหลด...',
    uploaded: 'อัปโหลดสำเร็จ',
    failed: 'อัปโหลดล้มเหลว'
  },

  // Video Information
  video: {
    info: 'ข้อมูลวิดีโอ',
    duration: 'ระยะเวลา',
    size: 'ขนาดไฟล์',
    format: 'รูปแบบ',
    resolution: 'ความละเอียด',
    fps: 'เฟรมต่อวินาที'
  },

  // Settings
  settings: {
    title: 'ตั้งค่าการแปล',
    subtitle: 'กำหนดค่าสำหรับการแปลและสร้างเสียงพากย์',
    
    // Language Settings
    language: {
      title: 'ตั้งค่าภาษา',
      source: 'ภาษาต้นทาง',
      target: 'ภาษาปลายทาง',
      auto: 'ตรวจจับอัตโนมัติ'
    },

    // Processing Mode
    mode: {
      title: 'โหมดการประมวลผล',
      enhanced_offline: 'โหมดออฟไลน์ขั้นสูง',
      online: 'โหมดออนไลน์',
      hybrid: 'โหมดผสม',
      description: {
        enhanced_offline: 'ใช้ AI แบบออฟไลน์ความแม่นยำสูง',
        online: 'ใช้ AI ออนไลน์คุณภาพเยี่ยม',
        hybrid: 'ผสมผสานออฟไลน์และออนไลน์'
      }
    },

    // Translation Engine
    translation: {
      title: 'เครื่องมือแปล',
      backend: 'ระบบแปล',
      engine: 'เอ็นจินแปล',
      offline: 'ออฟไลน์',
      online: 'ออนไลน์',
      openrouter: 'OpenRouter',
      gemini: 'Google Gemini',
      nllb: 'Meta NLLB'
    },

    // Voice & TTS
    voice: {
      title: 'ตั้งค่าเสียง',
      engine: 'เครื่องมือสร้างเสียง',
      type: 'ประเภทเสียง',
      speed: 'ความเร็วเสียง',
      pitch: 'ระดับเสียง',
      male: 'ผู้ชาย',
      female: 'ผู้หญิง',
      child: 'เด็ก',
      elder: 'ผู้สูงอายุ'
    },

    // Audio Settings
    audio: {
      title: 'ตั้งค่าเสียง',
      separation: 'แยกเสียง',
      mixing: 'ผสมเสียง',
      background: 'เสียงพื้นหลัง',
      vocals: 'เสียงร้อง',
      instrumental: 'เสียงดนตรี',
      gain: 'ระดับเสียง (dB)',
      enable: 'เปิดใช้งาน',
      disable: 'ปิดใช้งาน'
    },

    // Quality Settings
    quality: {
      title: 'คุณภาพ',
      fast: 'เร็ว',
      balanced: 'สมดุล',
      high: 'สูง',
      description: {
        fast: 'ประมวลผลเร็ว คุณภาพปานกลาง',
        balanced: 'สมดุลระหว่างความเร็วและคุณภาพ',
        high: 'คุณภาพสูงสุด ใช้เวลานาน'
      }
    },

    // Advanced Settings
    advanced: {
      title: 'ตั้งค่าขั้นสูง',
      show: 'แสดงตั้งค่าขั้นสูง',
      hide: 'ซ่อนตั้งค่าขั้นสูง',
      diarization: 'แยกคนพูด',
      timing: 'รักษาจังหวะเวลา',
      chunk: 'ขนาดส่วน (วินาที)',
      model: 'โมเดล ASR',
      device: 'อุปกรณ์ประมวลผล',
      cpu: 'CPU',
      gpu: 'GPU',
      auto: 'อัตโนมัติ'
    }
  },

  // Video Trimming
  trimming: {
    title: 'ตัดแต่งวิดีโอ',
    subtitle: 'เลือกส่วนของวิดีโอที่ต้องการแปล',
    enable: 'เปิดใช้งานการตัดวิดีโอ',
    mode: 'โหมดการตัด',
    manual: 'ตัดด้วยตนเอง',
    auto: 'ตัดอัตโนมัติ',
    startTime: 'เวลาเริ่มต้น',
    endTime: 'เวลาสิ้นสุด',
    duration: 'ระยะเวลาที่เลือก',
    preview: 'ดูตัวอย่าง',
    reset: 'รีเซ็ต'
  },

  // Processing
  processing: {
    title: 'กำลังประมวลผล',
    subtitle: 'กรุณารอสักครู่ ระบบกำลังแปลและสร้างเสียงพากย์ให้คุณ',
    stage: 'ขั้นตอน',
    progress: 'ความคืบหน้า',
    timeRemaining: 'เวลาที่เหลือ',
    currentFile: 'ไฟล์ปัจจุบัน',
    
    stages: {
      uploading: 'กำลังอัปโหลดไฟล์',
      extracting: 'กำลังแยกเสียง',
      transcribing: 'กำลังแปลงเสียงเป็นข้อความ',
      translating: 'กำลังแปลข้อความ',
      synthesizing: 'กำลังสร้างเสียงพากย์',
      mixing: 'กำลังผสมเสียง',
      rendering: 'กำลังสร้างวิดีโอ',
      finalizing: 'กำลังจัดเตรียมไฟล์',
      completed: 'เสร็จสิ้น'
    }
  },

  // Results & Download
  results: {
    title: 'ผลลัพธ์',
    subtitle: 'การแปลเสร็จสิ้น ดาวน์โหลดไฟล์ของคุณ',
    preview: 'ดูตัวอย่าง',
    download: 'ดาวน์โหลด',
    downloadVideo: 'ดาวน์โหลดวิดีโอ',
    downloadSubtitle: 'ดาวน์โหลดซับไตเติล',
    downloadAudio: 'ดาวน์โหลดเสียง',
    
    stats: {
      title: 'สถิติ',
      originalDuration: 'ระยะเวลาต้นฉบับ',
      processedDuration: 'ระยะเวลาที่ประมวลผล',
      wordsTranslated: 'จำนวนคำที่แปล',
      processingTime: 'เวลาในการประมวลผล',
      fileSize: 'ขนาดไฟล์'
    }
  },

  // Real-time Updates
  realtime: {
    title: 'การอัปเดตแบบเรียลไทม์',
    connected: 'เชื่อมต่อแล้ว',
    connecting: 'กำลังเชื่อมต่อ',
    disconnected: 'ตัดการเชื่อมต่อ',
    status: 'สถานะ',
    lastUpdate: 'อัปเดตล่าสุด',
    processLog: 'บันทึกการประมวลผล',
    hidden: 'ซ่อนอยู่',
    hideLog: 'ซ่อนบันทึก',
    showLog: 'แสดงบันทึก',
    expand: 'ขยาย',
    collapse: 'ย่อ',
    downloadLog: 'ดาวน์โหลดบันทึก',
    clearLog: 'ล้างบันทึก',
    waitingToStart: 'รอการเริ่มประมวลผล...',
    disconnectedFromServer: 'ตัดการเชื่อมต่อจากเซิร์ฟเวอร์',
    moreMessages: 'ข้อความเพิ่มเติม (คลิกขยายเพื่อดูทั้งหมด)'
  },

  // Speaker Profiles
  speakers: {
    title: 'โปรไฟล์คนพูด',
    subtitle: 'กำหนดเสียงสำหรับแต่ละคนพูด',
    speaker: 'คนพูด',
    voiceType: 'ประเภทเสียง',
    voice: 'เสียง',
    gender: 'เพศ',
    age: 'อายุ',
    confidence: 'ความมั่นใจ',
    auto: 'อัตโนมัติ',
    manual: 'กำหนดเอง'
  },

  // Timeline
  timeline: {
    title: 'ไทม์ไลน์',
    subtitle: 'ดูการจัดเรียงเสียงและข้อความ',
    time: 'เวลา',
    speaker: 'คนพูด',
    original: 'ต้นฉบับ',
    translated: 'แปลแล้ว',
    waveform: 'รูปคลื่นเสียง'
  },

  // Buttons
  buttons: {
    start: 'เริ่มต้น',
    stop: 'หยุด',
    pause: 'หยุดชั่วคราว',
    resume: 'ดำเนินการต่อ',
    cancel: 'ยกเลิก',
    reset: 'รีเซ็ต',
    save: 'บันทึก',
    load: 'โหลด',
    export: 'ส่งออก',
    import: 'นำเข้า',
    next: 'ถัดไป',
    previous: 'ก่อนหน้า',
    close: 'ปิด',
    ok: 'ตกลง',
    apply: 'นำไปใช้',
    refresh: 'รีเฟรช'
  },

  // Messages
  messages: {
    success: 'สำเร็จ',
    error: 'เกิดข้อผิดพลาด',
    warning: 'คำเตือน',
    info: 'ข้อมูล',
    loading: 'กำลังโหลด...',
    saving: 'กำลังบันทึก...',
    processing: 'กำลังประมวลผล...',
    
    errors: {
      fileTooBig: 'ไฟล์มีขนาดใหญ่เกินไป',
      unsupportedFormat: 'รูปแบบไฟล์ไม่รองรับ',
      uploadFailed: 'อัปโหลดล้มเหลว',
      processingFailed: 'การประมวลผลล้มเหลว',
      networkError: 'เกิดข้อผิดพลาดเครือข่าย',
      serverError: 'เกิดข้อผิดพลาดเซิร์ฟเวอร์'
    },

    successMessages: {
      fileUploaded: 'อัปโหลดไฟล์สำเร็จ',
      settingsSaved: 'บันทึกการตั้งค่าแล้ว',
      processingComplete: 'การประมวลผลเสร็จสิ้น',
      downloadReady: 'ไฟล์พร้อมดาวน์โหลด'
    }
  },

  // Tooltips & Help
  help: {
    fileUpload: 'เลือกไฟล์วิดีโอที่ต้องการแปล รองรับไฟล์ขนาดสูงสุด 2GB',
    sourceLanguage: 'ภาษาของวิดีโอต้นฉบับ เลือก "ตรวจจับอัตโนมัติ" หากไม่แน่ใจ',
    targetLanguage: 'ภาษาที่ต้องการแปล',
    processingMode: 'โหมดออฟไลน์จะประมวลผลในเครื่องคุณ โหมดออนไลน์จะใช้ AI บนคลาวด์',
    audioSeparation: 'แยกเสียงพูดออกจากเสียงดนตรีเพื่อแปลเฉพาะเสียงพูด',
    voiceType: 'เลือกประเภทเสียงที่ต้องการสำหรับเสียงพากย์',
    quality: 'คุณภาพสูงจะใช้เวลานานกว่าแต่ได้ผลลัพธ์ที่ดีกว่า'
  }
};
