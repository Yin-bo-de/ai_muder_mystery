import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import api from '../utils/api'

const Report = () => {
  const { sessionId } = useParams()
  const navigate = useNavigate()
  const [report, setReport] = useState({
    is_correct: false,
    feedback: '加载中...',
    truth: '',
    stats: {
      time_used: 0,
      round_used: 0,
      clue_rate: 0,
      accuracy: 0
    }
  })
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    // 调用API获取结案报告
    const fetchReport = async () => {
      try {
        const response = await api.get(`/game/report?session_id=${sessionId}`)
        const reportData = response.data
        setReport({
          is_correct: reportData.is_correct,
          feedback: reportData.feedback,
          truth: reportData.truth,
          stats: {
            time_used: reportData.stats.total_time,
            round_used: reportData.stats.total_rounds,
            clue_rate: reportData.stats.clue_collection_rate / 100,
            accuracy: reportData.stats.accuracy / 100
          }
        })
        setLoading(false)
      } catch (error) {
        console.error('Failed to fetch report:', error)
        setReport(prev => ({
          ...prev,
          feedback: '加载结案报告失败，请返回首页重新开始'
        }))
        setLoading(false)
      }
    }
    fetchReport()
  }, [sessionId])

  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60)
    const secs = seconds % 60
    return `${mins}分${secs}秒`
  }

  return (
    <div className="w-full h-full flex flex-col items-center justify-center p-6 relative overflow-hidden">
      {/* 背景特效 */}
      <div className="absolute inset-0 bg-gradient-to-br from-dark-900 via-dark-800 to-dark-900 z-0">
        <div className="absolute top-0 left-0 w-full h-full bg-[radial-gradient(circle_at_50%_50%,rgba(37,99,235,0.1),transparent_70%)]"></div>
      </div>

      <div className="relative z-10 max-w-4xl w-full">
        {/* 结果标题 */}
        <div className="text-center mb-8">
          <h1 className="text-5xl font-bold mb-4">
            {report.is_correct ? (
              <span className="text-neon-green">🎉 破案成功！</span>
            ) : (
              <span className="text-neon-red">😔 指认错误</span>
            )}
          </h1>
          <p className="text-xl text-gray-300">{report.feedback}</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-8 mb-8">
          {/* 案件真相 */}
          <div className="glass rounded-xl p-6">
            <h2 className="text-2xl font-semibold mb-4 neon-text-blue">案件真相</h2>
            <div className="text-gray-300 leading-relaxed whitespace-pre-wrap">
              {report.truth}
            </div>
          </div>

          {/* 探案统计 */}
          <div className="glass rounded-xl p-6">
            <h2 className="text-2xl font-semibold mb-4 neon-text-orange">探案数据</h2>
            <div className="space-y-4">
              <div className="flex justify-between items-center">
                <span className="text-gray-400">用时</span>
                <span className="text-xl font-semibold">{formatTime(report.stats.time_used)}</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-gray-400">对话轮数</span>
                <span className="text-xl font-semibold">{report.stats.round_used} 轮</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-gray-400">线索收集率</span>
                <span className="text-xl font-semibold">{(report.stats.clue_rate * 100).toFixed(0)}%</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-gray-400">推理准确率</span>
                <span className="text-xl font-semibold">{(report.stats.accuracy * 100).toFixed(0)}%</span>
              </div>
              <div className="mt-6">
                <div className="w-full bg-dark-700 rounded-full h-4 overflow-hidden">
                  <div
                    className={`h-full ${
                      report.is_correct ? 'bg-green-500' : 'bg-orange-500'
                    }`}
                    style={{ width: `${(report.stats.accuracy * 100)}%` }}
                  ></div>
                </div>
                <div className="text-right text-sm text-gray-400 mt-1">
                  综合得分: {(report.stats.accuracy * 100).toFixed(0)} 分
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* 操作按钮 */}
        <div className="flex justify-center gap-4">
          <button
            onClick={() => navigate('/')}
            className="px-8 py-3 bg-dark-700 hover:bg-dark-600 rounded-lg transition-colors"
          >
            返回首页
          </button>
          <button
            onClick={() => {
              // 重新开始游戏
              navigate('/')
              setTimeout(() => {
                window.location.reload()
              }, 100)
            }}
            className="px-8 py-3 bg-cta hover:bg-cta/80 rounded-lg btn-hover"
          >
            再来一局
          </button>
        </div>
      </div>
    </div>
  )
}

export default Report
