import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../utils/api'

const Home = () => {
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  const startNewGame = async () => {
    setLoading(true)
    try {
      const response = await api.post('/game/start', {})
      // api拦截器已经返回了response.data，所以这里直接从response.data获取
      const { session_id, case_intro, suspects } = response.data
      if (!session_id) {
        console.error('No session_id in response:', response)
        alert('获取游戏会话ID失败，请重试')
        return
      }
      // 存储初始数据到localStorage
      localStorage.setItem(`game_init_${session_id}`, JSON.stringify({ case_intro, suspects }))
      navigate(`/game/${session_id}`)
    } catch (error) {
      console.error('Failed to start game:', error)
      alert('启动游戏失败，请稍后重试')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="w-full h-full flex flex-col items-center justify-center relative overflow-hidden">
      {/* 背景特效 */}
      <div className="absolute inset-0 bg-gradient-to-br from-dark-900 via-dark-800 to-dark-900 z-0">
        <div className="absolute top-0 left-0 w-full h-full bg-[radial-gradient(circle_at_50%_50%,rgba(37,99,235,0.1),transparent_70%)]"></div>
        <div className="absolute bottom-0 right-0 w-full h-full bg-[radial-gradient(circle_at_80%_80%,rgba(249,115,22,0.1),transparent_50%)]"></div>
      </div>

      {/* 主内容 */}
      <div className="relative z-10 text-center max-w-3xl px-6">
        <h1 className="text-6xl md:text-7xl font-bold mb-6 neon-text-blue">
          AI 剧本杀
        </h1>
        <p className="text-2xl mb-4 text-gray-300">
          零门槛 · 高自由度 · 无限 replay
        </p>
        <p className="text-lg mb-12 text-gray-400 max-w-xl mx-auto">
          随时随地体验完整的剧本杀推理乐趣，所有嫌疑人由AI扮演，无需读本，无需等待队友，你就是刑侦队长！
        </p>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-12">
          <div className="glass rounded-xl p-6 hover:shadow-neon-blue transition-all duration-300">
            <div className="text-neon-blue text-4xl mb-3">🔍</div>
            <h3 className="text-xl font-semibold mb-2">零门槛开局</h3>
            <p className="text-gray-400">直接进入案发现场，无冗长读本环节</p>
          </div>
          <div className="glass rounded-xl p-6 hover:shadow-neon-blue transition-all duration-300">
            <div className="text-neon-blue text-4xl mb-3">🎭</div>
            <h3 className="text-xl font-semibold mb-2">高自由度</h3>
            <p className="text-gray-400">完全主导探案节奏，自由选择推理路径</p>
          </div>
          <div className="glass rounded-xl p-6 hover:shadow-neon-blue transition-all duration-300">
            <div className="text-neon-blue text-4xl mb-3">🔄</div>
            <h3 className="text-xl font-semibold mb-2">无限重玩</h3>
            <p className="text-gray-400">AI动态生成剧本，每次都是全新案件</p>
          </div>
        </div>

        <button
          onClick={startNewGame}
          disabled={loading}
          className="px-10 py-4 bg-cta text-white text-xl font-bold rounded-lg btn-hover disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {loading ? '生成案件中...' : '开始新案件'}
        </button>

        <p className="mt-8 text-gray-500 text-sm">
          每局游戏约30分钟，请准备好你的推理能力
        </p>
      </div>

      {/* 底部装饰 */}
      <div className="absolute bottom-8 left-0 right-0 text-center text-gray-500 text-sm z-10">
        <p>© 2026 AI 剧本杀 · 沉浸式探案体验</p>
      </div>
    </div>
  )
}

export default Home
