import React from 'react';

// This file provides a simplified version of the Video Trimmer component
// to ensure it displays correctly in the UI

const SimpleVideoTrimmer = ({
  enableTrimming, 
  setEnableTrimming,
  startTime,
  setStartTime,
  endTime,
  setEndTime
}) => {
  return (
    <div className="video-trimmer-container">
      <h4>✂️ ตัดวิดีโอก่อนแปล</h4>
      <div className="checkbox-row">
        <input 
          type="checkbox" 
          id="enable-trimming"
          checked={enableTrimming}
          onChange={(e) => setEnableTrimming(e.target.checked)}
        />
        <label htmlFor="enable-trimming">
          เปิดใช้การตัดวิดีโอ
        </label>
      </div>

      {enableTrimming && (
        <div className="trimming-controls">
          <div className="time-input-row">
            <div className="time-input">
              <label>เวลาเริ่มต้น (HH:MM:SS)</label>
              <input
                type="text"
                value={startTime}
                onChange={(e) => setStartTime(e.target.value)}
                placeholder="00:00:00"
                pattern="[0-9]{2}:[0-9]{2}:[0-9]{2}"
              />
            </div>
            <div className="time-input">
              <label>เวลาสิ้นสุด (HH:MM:SS)</label>
              <input
                type="text"
                value={endTime}
                onChange={(e) => setEndTime(e.target.value)}
                placeholder="00:10:00"
                pattern="[0-9]{2}:[0-9]{2}:[0-9]{2}"
              />
            </div>
          </div>
          <p className="help-text">
            ระบุช่วงเวลาที่คุณต้องการแปล ระบบจะทำการตัดวิดีโอก่อนประมวลผล
          </p>
        </div>
      )}

      <style jsx>{`
        .video-trimmer-container {
          border: 1px solid #e2e8f0;
          background-color: #f8fafc;
          padding: 16px;
          margin-bottom: 16px;
          border-radius: 8px;
        }
        h4 {
          margin-top: 0;
          margin-bottom: 16px;
          color: #4b5563;
        }
        .checkbox-row {
          display: flex;
          align-items: center;
          gap: 8px;
          margin-bottom: 16px;
        }
        .checkbox-row input[type="checkbox"] {
          width: 18px;
          height: 18px;
          accent-color: #8b5cf6;
        }
        .checkbox-row label {
          font-weight: 500;
        }
        .trimming-controls {
          padding: 16px;
          background-color: rgba(139, 92, 246, 0.05);
          border-radius: 6px;
        }
        .time-input-row {
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 16px;
          margin-bottom: 8px;
        }
        .time-input label {
          display: block;
          margin-bottom: 6px;
          font-size: 14px;
          color: #4b5563;
        }
        .time-input input {
          width: 100%;
          padding: 8px 12px;
          border: 1px solid rgba(139, 92, 246, 0.3);
          border-radius: 6px;
          background: white;
        }
        .help-text {
          margin-top: 8px;
          font-size: 14px;
          color: #6b7280;
          line-height: 1.4;
        }
      `}</style>
    </div>
  );
};

export default SimpleVideoTrimmer;
