import React from 'react';

export const VideoTrimmingExample: React.FC = () => {
  return (
    <div className="bg-gradient-to-r from-blue-50 to-indigo-50 rounded-lg p-6 border border-blue-200">
      <h3 className="text-lg font-semibold text-blue-800 mb-4">💡 ตัวอย่างการใช้งาน</h3>
      
      <div className="space-y-4">
        {/* ตัวอย่างที่ 1 */}
        <div className="bg-white rounded-lg p-4 border border-blue-100">
          <h4 className="font-medium text-blue-700 mb-2">📹 ตัวอย่างที่ 1: วิดีโอสัมมนา 2 ชั่วโมง</h4>
          <div className="text-sm text-gray-600 space-y-1">
            <p>• <strong>ปัญหา:</strong> วิดีโอยาว 2 ชั่วโมง แต่ต้องการแปลเฉพาะส่วนสำคัญ</p>
            <p>• <strong>วิธีแก้:</strong> ใช้การตัดแบบ Manual</p>
            <p>• <strong>การตั้งค่า:</strong> ตัดตั้งแต่ 15:30 ถึง 45:20 (29:50 นาที)</p>
            <p>• <strong>ผลลัพธ์:</strong> ลดเวลาและค่าใช้จ่ายลง 75%</p>
          </div>
        </div>

        {/* ตัวอย่างที่ 2 */}
        <div className="bg-white rounded-lg p-4 border border-blue-100">
          <h4 className="font-medium text-blue-700 mb-2">🎥 ตัวอย่างที่ 2: วิดีโอการเรียนที่มีช่วงเงียบ</h4>
          <div className="text-sm text-gray-600 space-y-1">
            <p>• <strong>ปัญหา:</strong> วิดีโอ 1 ชั่วโมง มีช่วงเงียบยาวๆ</p>
            <p>• <strong>วิธีแก้:</strong> ใช้การตัดแบบอัตโนมัติ</p>
            <p>• <strong>การตั้งค่า:</strong> เกณฑ์ 3 วินาที</p>
            <p>• <strong>ผลลัพธ์:</strong> ตัดส่วนเงียบออก ลดเวลา 20%</p>
          </div>
        </div>

        {/* ตัวอย่างที่ 3 */}
        <div className="bg-white rounded-lg p-4 border border-blue-100">
          <h4 className="font-medium text-blue-700 mb-2">🎬 ตัวอย่างที่ 3: วิดีโอสั้น 3 นาที</h4>
          <div className="text-sm text-gray-600 space-y-1">
            <p>• <strong>ปัญหา:</strong> วิดีโอสั้น ต้องการแปลทั้งหมด</p>
            <p>• <strong>วิธีแก้:</strong> ไม่ต้องตัด (เลือก "ไม่ตัด")</p>
            <p>• <strong>การตั้งค่า:</strong> ปิดการใช้งานการตัด</p>
            <p>• <strong>ผลลัพธ์:</strong> แปลทั้งหมดโดยไม่เสียเวลาเพิ่ม</p>
          </div>
        </div>

        {/* คำแนะนำทั่วไป */}
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
          <h4 className="font-medium text-yellow-800 mb-2">💡 คำแนะนำทั่วไป</h4>
          <div className="text-sm text-yellow-700 space-y-1">
            <p>• <strong>วิดีโอยาว (&gt;100MB):</strong> ใช้การตัดเพื่อประหยัดเวลาและค่าใช้จ่าย</p>
            <p>• <strong>วิดีโอที่มีช่วงเงียบ:</strong> ใช้การตัดอัตโนมัติเพื่อตัดส่วนที่ไม่จำเป็น</p>
            <p>• <strong>วิดีโอสั้น (&lt;5 นาที):</strong> ไม่ต้องตัด แปลทั้งหมดเลย</p>
            <p>• <strong>งานที่ต้องการคุณภาพสูง:</strong> เปิด "รักษาคุณภาพเสียง"</p>
          </div>
        </div>
      </div>
    </div>
  );
};
