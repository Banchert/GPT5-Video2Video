/**
 * Lao Language Translations
 * ການແປພາສາລາວ
 */

export const loTranslations = {
  // Navigation & General
  app: {
    title: 'AI Video Content Creator',
    subtitle: 'ສ້າງເນື້ອຫາວິດີໂອດ້ວຍ AI ອັດຕະໂນມັດ ແປພາສາ ສ້າງສຽງພາກ ແລະ ຈັດການເນື້ອຫາຄົບວົງຈອນ',
    createdBy: 'ສ້າງໂດຍ Victor Sign',
    version: 'ເວີຊັນ'
  },

  // Language Switcher
  language: {
    switcher: 'ປ່ຽນພາສາ',
    thai: 'ໄທ',
    lao: 'ລາວ',
    english: 'ອັງກິດ'
  },

  // Navigation Tabs
  tabs: {
    upload: 'ອັບໂຫລດ',
    settings: 'ຕັ້ງຄ່າ',
    trimming: 'ຕັດວິດີໂອ',
    processing: 'ກຳລັງປະມວນຜົນ'
  },

  // File Upload
  upload: {
    title: 'ອັບໂຫລດໄຟລ້ວິດີໂອ',
    subtitle: 'ເລືອກໄຟລ້ວິດີໂອທີ່ຕ້ອງການແປ ແລະ ສ້າງສຽງພາກ',
    dragDrop: 'ລາກໄຟລ້ມາວາງທີ່ນີ້ ຫຼື ຄິກເພື່ອເລືອກໄຟລ້',
    selectFile: 'ເລືອກໄຟລ້ວິດີໂອ',
    supportedFormats: 'ຮອງຮັບໄຟລ້: MP4, AVI, MOV, MKV, WEBM',
    maxSize: 'ຂະໜາດໄຟລ້ສູງສຸດ: 2GB',
    uploading: 'ກຳລັງອັບໂຫລດ...',
    uploaded: 'ອັບໂຫລດສຳເລັດ',
    failed: 'ອັບໂຫລດລົ້ມເຫລວ'
  },

  // Video Information
  video: {
    info: 'ຂໍ້ມູນວິດີໂອ',
    duration: 'ໄລຍະເວລາ',
    size: 'ຂະໜາດໄຟລ້',
    format: 'ຮູບແບບ',
    resolution: 'ຄວາມລະອຽດ',
    fps: 'ເຟຣມຕໍ່ວິນາທີ'
  },

  // Settings
  settings: {
    title: 'ຕັ້ງຄ່າການແປ',
    subtitle: 'ກຳນົດຄ່າສຳລັບການແປ ແລະ ການສ້າງສຽງພາກ',
    
    // Language Settings
    language: {
      title: 'ຕັ້ງຄ່າພາສາ',
      source: 'ພາສາຕົ້ນທາງ',
      target: 'ພາສາປາຍທາງ',
      auto: 'ກວດຈັບອັດຕະໂນມັດ'
    },

    // Processing Mode
    mode: {
      title: 'ໂໝດການປະມວນຜົນ',
      enhanced_offline: 'ໂໝດອອຟໄລນ໌ຂັ້ນສູງ',
      online: 'ໂໝດອອນໄລນ໌',
      hybrid: 'ໂໝດຜົນ',
      description: {
        enhanced_offline: 'ໃຊ້ AI ແບບອອຟໄລນ໌ຄວາມແມ່ນຍຳສູງ',
        online: 'ໃຊ້ AI ອອນໄລນ໌ຄຸນນະພາບເລີດ',
        hybrid: 'ປະສົມປະສານອອຟໄລນ໌ ແລະ ອອນໄລນ໌'
      }
    },

    // Translation Engine
    translation: {
      title: 'ເຄື່ອງມືແປ',
      backend: 'ລະບົບແປ',
      engine: 'ເອັນຈິນແປ',
      offline: 'ອອຟໄລນ໌',
      online: 'ອອນໄລນ໌',
      openrouter: 'OpenRouter',
      gemini: 'Google Gemini',
      nllb: 'Meta NLLB'
    },

    // Voice & TTS
    voice: {
      title: 'ຕັ້ງຄ່າສຽງ',
      engine: 'ເຄື່ອງມືສ້າງສຽງ',
      type: 'ປະເພດສຽງ',
      speed: 'ຄວາມໄວສຽງ',
      pitch: 'ລະດັບສຽງ',
      male: 'ຜູ້ຊາຍ',
      female: 'ຜູ້ຍິງ',
      child: 'ເດັກນ້ອຍ',
      elder: 'ຜູ້ສູງອາຍຸ'
    },

    // Audio Settings
    audio: {
      title: 'ຕັ້ງຄ່າສຽງ',
      separation: 'ແຍກສຽງ',
      mixing: 'ຜົນສຽງ',
      background: 'ສຽງພື້ນຫຼັງ',
      vocals: 'ສຽງຮ້ອງ',
      instrumental: 'ສຽງດົນຕີ',
      gain: 'ລະດັບສຽງ (dB)',
      enable: 'ເປີດໃຊ້ງານ',
      disable: 'ປິດໃຊ້ງານ'
    },

    // Quality Settings
    quality: {
      title: 'ຄຸນນະພາບ',
      fast: 'ໄວ',
      balanced: 'ສົມດຸນ',
      high: 'ສູງ',
      description: {
        fast: 'ປະມວນຜົນໄວ ຄຸນນະພາບປານກາງ',
        balanced: 'ສົມດຸນລະຫວ່າງຄວາມໄວ ແລະ ຄຸນນະພາບ',
        high: 'ຄຸນນະພາບສູງສຸດ ໃຊ້ເວລານານ'
      }
    },

    // Advanced Settings
    advanced: {
      title: 'ຕັ້ງຄ່າຂັ້ນສູງ',
      show: 'ສະແດງຕັ້ງຄ່າຂັ້ນສູງ',
      hide: 'ເຊື່ອງຕັ້ງຄ່າຂັ້ນສູງ',
      diarization: 'ແຍກຄົນເວົ້າ',
      timing: 'ຮັກສາຈັງຫວະເວລາ',
      chunk: 'ຂະໜາດສ່ວນ (ວິນາທີ)',
      model: 'ໂມເດລ ASR',
      device: 'ອຸປະກອນປະມວນຜົນ',
      cpu: 'CPU',
      gpu: 'GPU',
      auto: 'ອັດຕະໂນມັດ'
    }
  },

  // Video Trimming
  trimming: {
    title: 'ຕັດແຕ່ງວິດີໂອ',
    subtitle: 'ເລືອກສ່ວນຂອງວິດີໂອທີ່ຕ້ອງການແປ',
    enable: 'ເປີດໃຊ້ງານການຕັດວິດີໂອ',
    mode: 'ໂໝດການຕັດ',
    manual: 'ຕັດດ້ວຍຕົນເອງ',
    auto: 'ຕັດອັດຕະໂນມັດ',
    startTime: 'ເວລາເລີ່ມຕົ້ນ',
    endTime: 'ເວລາສິ້ນສຸດ',
    duration: 'ໄລຍະເວລາທີ່ເລືອກ',
    preview: 'ເບິ່ງຕົວຢ່າງ',
    reset: 'ຣີເຊັດ'
  },

  // Processing
  processing: {
    title: 'ກຳລັງປະມວນຜົນ',
    subtitle: 'ກະລຸນາລໍຖ້າສັກຄູ່ ລະບົບກຳລັງແປ ແລະ ສ້າງສຽງພາກໃຫ້ທ່ານ',
    stage: 'ຂັ້ນຕອນ',
    progress: 'ຄວາມຄືບໜ້າ',
    timeRemaining: 'ເວລາທີ່ເຫຼືອ',
    currentFile: 'ໄຟລ້ປັດຈຸບັນ',
    
    stages: {
      uploading: 'ກຳລັງອັບໂຫລດໄຟລ້',
      extracting: 'ກຳລັງແຍກສຽງ',
      transcribing: 'ກຳລັງແປງສຽງເປັນຂໍ້ຄວາມ',
      translating: 'ກຳລັງແປຂໍ້ຄວາມ',
      synthesizing: 'ກຳລັງສ້າງສຽງພາກ',
      mixing: 'ກຳລັງຜົນສຽງ',
      rendering: 'ກຳລັງສ້າງວິດີໂອ',
      finalizing: 'ກຳລັງຈັດຕຽມໄຟລ້',
      completed: 'ເສັດສິ້ນ'
    }
  },

  // Results & Download
  results: {
    title: 'ຜົນລັດ',
    subtitle: 'ການແປເສັດສິ້ນ ດາວໂຫລດໄຟລ້ຂອງທ່ານ',
    preview: 'ເບິ່ງຕົວຢ່າງ',
    download: 'ດາວໂຫລດ',
    downloadVideo: 'ດາວໂຫລດວິດີໂອ',
    downloadSubtitle: 'ດາວໂຫລດຊັບໄຕເຕີນ',
    downloadAudio: 'ດາວໂຫລດສຽງ',
    
    stats: {
      title: 'ສະຖິຕິ',
      originalDuration: 'ໄລຍະເວລາຕົ້ນສະບັບ',
      processedDuration: 'ໄລຍະເວລາທີ່ປະມວນຜົນ',
      wordsTranslated: 'ຈຳນວນຄຳທີ່ແປ',
      processingTime: 'ເວລາໃນການປະມວນຜົນ',
      fileSize: 'ຂະໜາດໄຟລ້'
    }
  },

  // Real-time Updates
  realtime: {
    title: 'ການອັບເດດແບບເຣຍໄທມ໌',
    connected: 'ເຊື່ອມຕໍ່ແລ້ວ',
    connecting: 'ກຳລັງເຊື່ອມຕໍ່',
    disconnected: 'ຕັດການເຊື່ອມຕໍ່',
    status: 'ສະຖານະ',
    lastUpdate: 'ອັບເດດລ່າສຸດ'
  },

  // Speaker Profiles
  speakers: {
    title: 'ໂປຣໄຟລ໌ຄົນເວົ້າ',
    subtitle: 'ກຳນົດສຽງສຳລັບແຕ່ລະຄົນເວົ້າ',
    speaker: 'ຄົນເວົ້າ',
    voiceType: 'ປະເພດສຽງ',
    voice: 'ສຽງ',
    gender: 'ເພດ',
    age: 'ອາຍຸ',
    confidence: 'ຄວາມໝັ້ນໃຈ',
    auto: 'ອັດຕະໂນມັດ',
    manual: 'ກຳນົດເອງ'
  },

  // Timeline
  timeline: {
    title: 'ໄທມ໌ໄລນ໌',
    subtitle: 'ເບິ່ງການຈັດເຣຍງສຽງ ແລະ ຂໍ້ຄວາມ',
    time: 'ເວລາ',
    speaker: 'ຄົນເວົ້າ',
    original: 'ຕົ້ນສະບັບ',
    translated: 'ແປແລ້ວ',
    waveform: 'ຮູບຄື່ນສຽງ'
  },

  // Buttons
  buttons: {
    start: 'ເລີ່ມຕົ້ນ',
    stop: 'ຢຸດ',
    pause: 'ຢຸດຊົ່ວຄາວ',
    resume: 'ດຳເນີນການຕໍ່',
    cancel: 'ຍົກເລີກ',
    reset: 'ຣີເຊັດ',
    save: 'ບັນທຶກ',
    load: 'ໂຫລດ',
    export: 'ສົ່ງອອກ',
    import: 'ນຳເຂົ້າ',
    next: 'ຕໍ່ໄປ',
    previous: 'ກ່ອນໜ້າ',
    close: 'ປິດ',
    ok: 'ຕົກລົງ',
    apply: 'ນຳໄປໃຊ້',
    refresh: 'ຣີເຟຣຊ'
  },

  // Messages
  messages: {
    success: 'ສຳເລັດ',
    error: 'ເກີດຂໍ້ຜິດພາດ',
    warning: 'ຄຳເຕືອນ',
    info: 'ຂໍ້ມູນ',
    loading: 'ກຳລັງໂຫລດ...',
    saving: 'ກຳລັງບັນທຶກ...',
    processing: 'ກຳລັງປະມວນຜົນ...',
    
    errors: {
      fileTooBig: 'ໄຟລ້ມີຂະໜາດໃຫຍ່ເກີນໄປ',
      unsupportedFormat: 'ຮູບແບບໄຟລ້ບໍ່ຮອງຮັບ',
      uploadFailed: 'ອັບໂຫລດລົ້ມເຫລວ',
      processingFailed: 'ການປະມວນຜົນລົ້ມເຫລວ',
      networkError: 'ເກີດຂໍ້ຜິດພາດເຄືອຂ່າຍ',
      serverError: 'ເກີດຂໍ້ຜິດພາດເຊີເວີ'
    },

    success: {
      fileUploaded: 'ອັບໂຫລດໄຟລ້ສຳເລັດ',
      settingsSaved: 'ບັນທຶກການຕັ້ງຄ່າແລ້ວ',
      processingComplete: 'ການປະມວນຜົນເສັດສິ້ນ',
      downloadReady: 'ໄຟລ້ພ້ອມດາວໂຫລດ'
    }
  },

  // Tooltips & Help
  help: {
    fileUpload: 'ເລືອກໄຟລ້ວິດີໂອທີ່ຕ້ອງການແປ ຮອງຮັບໄຟລ້ຂະໜາດສູງສຸດ 2GB',
    sourceLanguage: 'ພາສາຂອງວິດີໂອຕົ້ນສະບັບ ເລືອກ "ກວດຈັບອັດຕະໂນມັດ" ຫາກບໍ່ແນ່ໃຈ',
    targetLanguage: 'ພາສາທີ່ຕ້ອງການແປ',
    processingMode: 'ໂໝດອອຟໄລນ໌ຈະປະມວນຜົນໃນເຄື່ອງທ່ານ ໂໝດອອນໄລນ໌ຈະໃຊ້ AI ເທິງຄລາວ',
    audioSeparation: 'ແຍກສຽງເວົ້າອອກຈາກສຽງດົນຕີເພື່ອແປສະເພາະສຽງເວົ້າ',
    voiceType: 'ເລືອກປະເພດສຽງທີ່ຕ້ອງການສຳລັບສຽງພາກ',
    quality: 'ຄຸນນະພາບສູງຈະໃຊ້ເວລານານກວ່າແຕ່ໄດ້ຜົນລັດທີ່ດີກວ່າ'
  }
};