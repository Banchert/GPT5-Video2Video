import React from 'react';
import './video-trimmer.css';

/**
 * Video Trimmer component for GPT5 Video Translate
 * This component allows users to trim videos before translation
 */
const AdvancedVideoTrimmer = ({ 
  enableTrimming, 
  setEnableTrimming, 
  startTime, 
  setStartTime, 
  endTime, 
  setEndTime 
}) => {
  // Validate time format (HH:MM:SS)
  const validateTimeFormat = (time) => {
    const regex = /^([0-9]{2}):([0-9]{2}):([0-9]{2})$/;
    if (!regex.test(time)) return false;
    
    const [hours, minutes, seconds] = time.split(':').map(Number);
    return (
      hours >= 0 && hours <= 99 &&
      minutes >= 0 && minutes <= 59 &&
      seconds >= 0 && seconds <= 59
    );
  };
  
  // Format input to maintain HH:MM:SS format
  const formatTimeInput = (value) => {
    // Only allow numbers and colons
    const cleaned = value.replace(/[^0-9:]/g, '');
    
    // Split by colons
    const parts = cleaned.split(':');
    
    // Ensure we have exactly 3 parts
    while (parts.length < 3) parts.push('00');
    if (parts.length > 3) parts.length = 3;
    
    // Ensure each part has exactly 2 digits
    return parts.map(part => {
      if (part.length > 2) return part.slice(0, 2);
      if (part.length < 2) return part.padStart(2, '0');
      return part;
    }).join(':');
  };
  
  // Handle time input changes
  const handleTimeChange = (setter, value) => {
    const formatted = formatTimeInput(value);
    setter(formatted);
  };
  
  // Determine if the current time range is valid
  const isValidTimeRange = () => {
    if (!validateTimeFormat(startTime) || !validateTimeFormat(endTime)) {
      return false;
    }
    
    // Convert to seconds for comparison
    const startSeconds = timeToSeconds(startTime);
    const endSeconds = timeToSeconds(endTime);
    
    return endSeconds > startSeconds;
  };
  
  // Convert HH:MM:SS to seconds
  const timeToSeconds = (time) => {
    const [hours, minutes, seconds] = time.split(':').map(Number);
    return (hours * 3600) + (minutes * 60) + seconds;
  };
  
  return (
    <div className="video-trimmer-section">
      <div className="video-trimmer-header">
        <input
          type="checkbox"
          id="trim-video-checkbox"
          checked={enableTrimming}
          onChange={(e) => setEnableTrimming(e.target.checked)}
        />
        <label htmlFor="trim-video-checkbox">✂️ ตัดวิดีโอก่อนแปล</label>
      </div>
      
      {enableTrimming && (
        <div className="video-trimmer-controls">
          <div className="time-inputs">
            <div className="time-input">
              <label>เวลาเริ่มต้น (HH:MM:SS)</label>
              <input
                type="text"
                value={startTime}
                onChange={(e) => handleTimeChange(setStartTime, e.target.value)}
                placeholder="00:00:00"
                pattern="[0-9]{2}:[0-9]{2}:[0-9]{2}"
              />
            </div>
            
            <div className="time-input">
              <label>เวลาสิ้นสุด (HH:MM:SS)</label>
              <input
                type="text"
                value={endTime}
                onChange={(e) => handleTimeChange(setEndTime, e.target.value)}
                placeholder="00:10:00"
                pattern="[0-9]{2}:[0-9]{2}:[0-9]{2}"
              />
            </div>
          </div>
          
          <p className="help-text">
            ระบุช่วงเวลาที่คุณต้องการแปล ระบบจะทำการตัดวิดีโอก่อนประมวลผล
            {!isValidTimeRange() && enableTrimming && (
              <span style={{ color: '#ef4444', display: 'block', marginTop: '4px' }}>
                ⚠️ กรุณาตรวจสอบรูปแบบเวลาให้ถูกต้อง (HH:MM:SS) และเวลาสิ้นสุดต้องมากกว่าเวลาเริ่มต้น
              </span>
            )}
          </p>
        </div>
      )}
    </div>
  );
};

export default AdvancedVideoTrimmer;
