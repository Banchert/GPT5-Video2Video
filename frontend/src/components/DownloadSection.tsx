import React, { useState, useCallback } from 'react'
import { Button, Space, message, Tooltip, Card, Typography, Divider } from 'antd'
import { 
  DownloadOutlined, 
  EyeOutlined, 
  PlayCircleOutlined,
  FileTextOutlined,
  VideoCameraOutlined,
  AudioOutlined,
  ShareAltOutlined,
  CopyOutlined
} from '@ant-design/icons'
import type { TranslationJob, TimelineData } from '../types/video-translation'

const { Title, Text } = Typography

interface DownloadSectionProps {
  job: TranslationJob
  timelineData?: TimelineData | null
}

export const DownloadSection: React.FC<DownloadSectionProps> = ({ job, timelineData }) => {
  const [downloading, setDownloading] = useState<string | null>(null)

  const getBackendUrl = useCallback(() => {
    const envUrl = (import.meta as any).env?.VITE_BACKEND_URL as string | undefined
    if (envUrl && typeof envUrl === 'string' && envUrl.trim().length > 0) {
      return envUrl.replace(/\/$/, '')
    }
    const isDev = Boolean((import.meta as any).env?.DEV)
    if (isDev) {
      return '/api'
    }
    if (typeof window !== 'undefined' && window.location?.origin) {
      return window.location.origin
    }
    return 'http://127.0.0.1:8181'
  }, [])

  const handleDownload = async (type: 'video' | 'audio' | 'subtitle' | 'log') => {
    if (!job?.job_id) {
      message.error('ไม่พบ Job ID')
      return
    }

    setDownloading(type)
    
    try {
      const backendUrl = getBackendUrl()
      let downloadUrl = ''
      let filename = ''

      switch (type) {
        case 'video':
          downloadUrl = `${backendUrl}/download/${job.job_id}`
          filename = `translated_video_${job.job_id}.mp4`
          break
        case 'audio':
          downloadUrl = `${backendUrl}/download/${job.job_id}?format=audio`
          filename = `translated_audio_${job.job_id}.wav`
          break
        case 'subtitle':
          downloadUrl = `${backendUrl}/artifacts/${job.job_id}`
          // Handle subtitle files differently as it returns a list
          const response = await fetch(downloadUrl)
          if (response.ok) {
            const data = await response.json()
            if (data.files && data.files.length > 0) {
              // Download the first subtitle file
              const subtitleUrl = `${backendUrl}/download/file/${job.job_id}:${data.files[0].split('/').pop()}`
              downloadUrl = subtitleUrl
              filename = `subtitles_${job.job_id}.srt`
            } else {
              message.warning('ไม่พบไฟล์ซับไตเติล')
              return
            }
          }
          break
        case 'log':
          downloadUrl = `${backendUrl}/logs/${job.job_id}`
          const logResponse = await fetch(downloadUrl)
          if (logResponse.ok) {
            const logData = await logResponse.json()
            const logContent = logData.logs.join('\n')
            const blob = new Blob([logContent], { type: 'text/plain' })
            const url = URL.createObjectURL(blob)
            const a = document.createElement('a')
            a.href = url
            a.download = `translation_log_${job.job_id}.txt`
            document.body.appendChild(a)
            a.click()
            document.body.removeChild(a)
            URL.revokeObjectURL(url)
            message.success('ดาวน์โหลด Log สำเร็จ')
            return
          }
          break
      }

      if (downloadUrl && type !== 'log') {
        // Create download link
        const a = document.createElement('a')
        a.href = downloadUrl
        a.download = filename
        a.target = '_blank'
        document.body.appendChild(a)
        a.click()
        document.body.removeChild(a)
        message.success(`ดาวน์โหลด${type === 'video' ? 'วิดีโอ' : type === 'audio' ? 'เสียง' : 'ซับไตเติล'}สำเร็จ`)
      }

    } catch (error) {
      console.error('Download error:', error)
      message.error(`เกิดข้อผิดพลาดในการดาวน์โหลด: ${error}`)
    } finally {
      setDownloading(null)
    }
  }

  const handlePreview = () => {
    if (!job?.job_id) return
    
    const backendUrl = getBackendUrl()
    const previewUrl = `${backendUrl}/download/${job.job_id}`
    window.open(previewUrl, '_blank')
  }

  const handleCopyLink = async () => {
    if (!job?.job_id) return
    
    const backendUrl = getBackendUrl()
    const shareUrl = `${backendUrl}/download/${job.job_id}`
    
    try {
      await navigator.clipboard.writeText(shareUrl)
      message.success('คัดลอกลิงก์สำเร็จ')
    } catch (error) {
      message.error('ไม่สามารถคัดลอกลิงก์ได้')
    }
  }

  if (!job?.job_id) {
    return (
      <Card>
        <div className="text-center py-8">
          <Text type="secondary">ไม่พบข้อมูลงาน</Text>
        </div>
      </Card>
    )
  }

  return (
    <div className="space-y-4">
      {/* Main Download Card */}
      <Card 
        title={
          <div className="flex items-center space-x-2">
            <DownloadOutlined className="text-green-500" />
            <span>ดาวน์โหลดไฟล์ผลลัพธ์</span>
          </div>
        }
        className="shadow-lg"
      >
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {/* Video Download */}
          <div className="text-center">
            <Button
              type="primary"
              size="large"
              icon={<VideoCameraOutlined />}
              loading={downloading === 'video'}
              onClick={() => handleDownload('video')}
              className="w-full mb-2"
            >
              วิดีโอแปลแล้ว
            </Button>
            <Text type="secondary" className="text-xs">
              ไฟล์วิดีโอพร้อมเสียงแปล
            </Text>
          </div>

          {/* Audio Download */}
          <div className="text-center">
            <Button
              size="large"
              icon={<AudioOutlined />}
              loading={downloading === 'audio'}
              onClick={() => handleDownload('audio')}
              className="w-full mb-2"
            >
              เสียงแปลแล้ว
            </Button>
            <Text type="secondary" className="text-xs">
              ไฟล์เสียงเท่านั้น
            </Text>
          </div>

          {/* Subtitle Download */}
          <div className="text-center">
            <Button
              size="large"
              icon={<FileTextOutlined />}
              loading={downloading === 'subtitle'}
              onClick={() => handleDownload('subtitle')}
              className="w-full mb-2"
            >
              ซับไตเติล
            </Button>
            <Text type="secondary" className="text-xs">
              ไฟล์ .srt สำหรับซับไตเติล
            </Text>
          </div>

          {/* Log Download */}
          <div className="text-center">
            <Button
              size="large"
              icon={<FileTextOutlined />}
              loading={downloading === 'log'}
              onClick={() => handleDownload('log')}
              className="w-full mb-2"
            >
              Log ไฟล์
            </Button>
            <Text type="secondary" className="text-xs">
              บันทึกการประมวลผล
            </Text>
          </div>
        </div>

        <Divider />

        {/* Action Buttons */}
        <div className="flex justify-center">
          <Space size="middle">
            <Tooltip title="ดูตัวอย่างในแท็บใหม่">
              <Button
                icon={<EyeOutlined />}
                onClick={handlePreview}
              >
                ดูตัวอย่าง
              </Button>
            </Tooltip>

            <Tooltip title="เล่นวิดีโอในเบราว์เซอร์">
              <Button
                icon={<PlayCircleOutlined />}
                onClick={handlePreview}
              >
                เล่นวิดีโอ
              </Button>
            </Tooltip>

            <Tooltip title="คัดลอกลิงก์สำหรับแชร์">
              <Button
                icon={<CopyOutlined />}
                onClick={handleCopyLink}
              >
                คัดลอกลิงก์
              </Button>
            </Tooltip>

            <Tooltip title="แชร์ไปยัง Social Media">
              <Button
                icon={<ShareAltOutlined />}
                type="dashed"
              >
                แชร์
              </Button>
            </Tooltip>
          </Space>
        </div>
      </Card>

      {/* Job Information */}
      <Card title="ข้อมูลงาน" size="small">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
          <div>
            <Text strong>Job ID:</Text>
            <br />
            <Text code copyable={{ text: job.job_id }}>
              {job.job_id.substring(0, 8)}...
            </Text>
          </div>
          <div>
            <Text strong>สถานะ:</Text>
            <br />
            <Text className={job.status === 'completed' ? 'text-green-600' : 'text-blue-600'}>
              {job.status === 'completed' ? '✅ เสร็จสิ้น' : job.status}
            </Text>
          </div>
          <div>
            <Text strong>สร้างเมื่อ:</Text>
            <br />
            <Text>
              {new Date(job.created_at).toLocaleString('th-TH')}
            </Text>
          </div>
          <div>
            <Text strong>อัปเดตล่าสุด:</Text>
            <br />
            <Text>
              {new Date(job.updated_at).toLocaleString('th-TH')}
            </Text>
          </div>
        </div>
      </Card>

      {/* Timeline Data (if available) */}
      {timelineData && (
        <Card title="ข้อมูล Timeline" size="small">
          <Text type="secondary">
            พบ {timelineData.segments?.length || 0} segments ในไฟล์
          </Text>
        </Card>
      )}
    </div>
  )
}
