import { useState, useEffect, useRef, useCallback } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import api, { requestClue } from '../utils/api'

// 简单模态框组件
const Modal = ({ title, children, onClose }) => (
  <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50 p-4">
    <div className="bg-dark-800 border border-white/20 rounded-xl p-6 max-w-md w-full">
      <h3 className="text-xl font-bold text-neon-orange mb-4">{title}</h3>
      <div className="mb-6">{children}</div>
      <button
        onClick={onClose}
        className="w-full py-2 bg-primary hover:bg-primary/80 rounded-lg transition-colors"
      >
        知道了
      </button>
    </div>
  </div>
)

// 打字机效果组件
const TypewriterMessage = ({ from, content, onComplete, startDelay = 0 }) => {
  const [displayText, setDisplayText] = useState('')
  const [isTyping, setIsTyping] = useState(false)
  const indexRef = useRef(0)
  const startedRef = useRef(false)
  const completedRef = useRef(false) // 确保onComplete只调用一次
  const typeTimerRef = useRef(null)
  const startTimerRef = useRef(null)

  // 确保content是字符串，避免undefined或其他类型导致异常
  const safeContent = typeof content === 'string' ? content : String(content || '')

  useEffect(() => {
    // 当content变化时，重置所有状态，重新开始打字机效果
    indexRef.current = 0
    startedRef.current = false
    completedRef.current = false
    setDisplayText('')

    if (startedRef.current) return
    startedRef.current = true

    startTimerRef.current = setTimeout(() => {
      setIsTyping(true)

      const typeChar = () => {
        // 处理内容为空的情况
        if (indexRef.current >= safeContent.length) {
          setDisplayText(safeContent)
          setIsTyping(false)
          if (!completedRef.current && onComplete) {
            completedRef.current = true
            onComplete()
          }
          return
        }

        setDisplayText(safeContent.slice(0, indexRef.current + 1))
        indexRef.current++
        typeTimerRef.current = setTimeout(typeChar, 30)
      }

      typeChar()
    }, startDelay)

    return () => {
      if (startTimerRef.current) clearTimeout(startTimerRef.current)
      if (typeTimerRef.current) clearTimeout(typeTimerRef.current)
    }
  }, [safeContent, onComplete, startDelay])

  return (
    <div className="flex justify-start">
      <div className="max-w-[80%] rounded-lg p-4 bg-dark-800/80 text-white rounded-tl-none border border-white/10">
        <div className="text-xs opacity-70 mb-1">{from}</div>
        <div className="whitespace-pre-wrap">
          {displayText}
          {isTyping && <span className="animate-pulse">|</span>}
        </div>
      </div>
    </div>
  )
}

const Game = () => {
  const { sessionId } = useParams()
  const navigate = useNavigate()
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [suspects, setSuspects] = useState([])
  const [clues, setClues] = useState([])
  const [readClueIds, setReadClueIds] = useState(new Set())
  const [selectedSuspect, setSelectedSuspect] = useState(null)
  const [loading, setLoading] = useState(false)
  const [gameStatus, setGameStatus] = useState({
    remaining_time: 1800,
    current_round: 0,
    max_round: 100,
    game_status: 'playing'
  })
  const [clueTab, setClueTab] = useState('all')
  const [clueSearch, setClueSearch] = useState('')
  const [showMentionList, setShowMentionList] = useState(false)
  const [mentionFilter, setMentionFilter] = useState('')
  const [showEveryoneHint, setShowEveryoneHint] = useState(false)
  const [gameEnded, setGameEnded] = useState(false)
  const [showGameEndModal, setShowGameEndModal] = useState(false)
  const [pendingMessages, setPendingMessages] = useState([])
  const pendingMessagesRef = useRef([]) // 用ref保存pendingMessages避免闭包问题
  const [typingIndex, setTypingIndex] = useState(0)
  const [requestingClue, setRequestingClue] = useState(false)
  const [showClueModal, setShowClueModal] = useState(false)
  const [clueModalData, setClueModalData] = useState({ title: '', content: '' })

  const inputRef = useRef(null)
  const messagesEndRef = useRef(null)

  // 滚动到底部
  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [])

  // 监听消息变化，滚动到底部
  useEffect(() => {
    scrollToBottom()
  }, [messages, pendingMessages, typingIndex, scrollToBottom])

  // 初始化游戏数据
  useEffect(() => {
    const initGame = async () => {
      try {
        const initDataStr = localStorage.getItem(`game_init_${sessionId}`)
        if (initDataStr) {
          const { case_intro, suspects } = JSON.parse(initDataStr)
          setMessages([{ role: '系统', content: case_intro, isSystem: true }])
          setSuspects(suspects.map(s => ({
            ...s,
            avatar: s.identity.includes('老板') ? '👨‍💼' : s.identity.includes('女友') ? '👩' : '👨'
          })))
        }

        const response = await api.get(`/game/status?session_id=${sessionId}`)
        const { remaining_time, current_round, max_round, game_status } = response.data
        setGameStatus({
          remaining_time,
          current_round,
          max_round: max_round || 100,
          game_status
        })

        if (game_status === 'finished') {
          setGameEnded(true)
          setShowGameEndModal(true)
        }
      } catch (error) {
        console.error('Failed to initialize game:', error)
        setMessages([{
          role: '系统',
          content: '游戏初始化失败，请返回首页重新开始',
          isSystem: true
        }])
      }
    }
    initGame()
  }, [sessionId])

  // 时间同步定时器
  const timerRef = useRef(null)
  const syncTimerRef = useRef(null)

  useEffect(() => {
    timerRef.current = setInterval(() => {
      setGameStatus(prev => {
        if (prev.remaining_time <= 0) {
          if (timerRef.current) clearInterval(timerRef.current)
          return prev
        }
        const newRemaining = prev.remaining_time - 1
        if (newRemaining <= 0) {
          setGameEnded(true)
          setShowGameEndModal(true)
        }
        return {
          ...prev,
          remaining_time: newRemaining
        }
      })
    }, 1000)

    syncTimerRef.current = setInterval(async () => {
      try {
        const response = await api.get(`/game/status?session_id=${sessionId}`)
        const { remaining_time, current_round, max_round, game_status } = response.data
        setGameStatus(prev => ({
          ...prev,
          remaining_time,
          current_round,
          max_round: max_round || 100,
          game_status
        }))
        if (game_status === 'finished') {
          setGameEnded(true)
          setShowGameEndModal(true)
          if (timerRef.current) clearInterval(timerRef.current)
          if (syncTimerRef.current) clearInterval(syncTimerRef.current)
        }
      } catch (error) {
        console.error('Failed to sync game status:', error)
      }
    }, 30000)

    return () => {
      if (timerRef.current) clearInterval(timerRef.current)
      if (syncTimerRef.current) clearInterval(syncTimerRef.current)
    }
  }, [sessionId])

  // 检查是否包含"大家"、"所有人"等关键词
  useEffect(() => {
    const keywords = ['大家', '所有人', '各位', 'all']
    const hasKeyword = keywords.some(keyword => input.includes(keyword))
    setShowEveryoneHint(hasKeyword)
  }, [input])

  // 选择嫌疑人
  const handleSuspectSelect = (suspect) => {
    setSelectedSuspect(suspect)
    setInput(`@${suspect.name} `)
    inputRef.current?.focus()
  }

  // 处理@候选人选择
  const handleMentionSelect = (suspect) => {
    const atIndex = input.lastIndexOf('@')
    const beforeAt = input.substring(0, atIndex + 1)
    setInput(`${beforeAt}${suspect.name} `)
    setShowMentionList(false)
    inputRef.current?.focus()
  }

  // 处理输入框变化，检测@符号
  const handleInputChange = (e) => {
    const value = e.target.value
    setInput(value)

    const lastAt = value.lastIndexOf('@')
    if (lastAt !== -1) {
      const afterAt = value.substring(lastAt + 1)
      const hasContentAfterAt = afterAt.length > 0 && !/\s/.test(afterAt[0])

      if (!hasContentAfterAt || afterAt.length === 0) {
        setShowMentionList(true)
        setMentionFilter(afterAt)
      } else {
        setShowMentionList(false)
      }
    } else {
      setShowMentionList(false)
    }
  }

  // 过滤候选人
  const filteredSuspects = suspects.filter(suspect =>
    suspect.name.toLowerCase().includes(mentionFilter.toLowerCase())
  )

  // 打字机效果完成回调
  const handleTypewriterComplete = useCallback(() => {
    setTypingIndex(prev => {
      const next = prev + 1
      const pending = pendingMessagesRef.current

      // 将刚刚打完的这条消息加入到历史消息中
      if (prev < pending.length) {
        setMessages(prevMsgs => {
          // 避免重复添加：检查最后一条消息是否和当前要加的一样
          const lastMsg = prevMsgs[prevMsgs.length - 1]
          const currentMsg = pending[prev]
          if (lastMsg && lastMsg.role === currentMsg.role && lastMsg.content === currentMsg.content) {
            return prevMsgs // 已经存在，不重复添加
          }
          return [...prevMsgs, currentMsg]
        })
      }

      if (next >= pending.length) {
        // 所有消息都显示完成
        setPendingMessages([])
        pendingMessagesRef.current = []
        setLoading(false)
      }
      return next
    })
  }, []) // 无依赖，使用ref访问最新数据

  // 发送消息
  const handleSendMessage = async (e) => {
    e.preventDefault()
    if (!input.trim() || loading || gameEnded) return

    const userMessage = { role: '你', content: input, isUser: true }
    setMessages(prev => [...prev, userMessage])
    setInput('')
    setShowMentionList(false)
    setShowEveryoneHint(false)
    setLoading(true)
    setPendingMessages([])
    pendingMessagesRef.current = []
    setTypingIndex(0)

    try {
      const response = await api.post('/game/send_message', {
        session_id: sessionId,
        message: input
      })

      const responseData = response.data
      const { messages, new_clues, current_round, max_round, game_status, game_ended } = responseData

      // 更新游戏状态
      setGameStatus(prev => ({
        ...prev,
        current_round,
        max_round: max_round || 100,
        game_status
      }))

      // 添加新线索
      if (new_clues && new_clues.length > 0) {
        setClues(prev => [...prev, ...new_clues])
      }

      // 处理回复 - 支持多条消息
      let newPendingMessages = []
      if (messages && Array.isArray(messages) && messages.length > 0) {
        newPendingMessages = messages.map(msg => ({
          role: msg.from || '未知角色',
          content: msg.content || '[该角色暂无回复]'
        }))
      } else if (responseData.from && responseData.content) {
        // 兼容单条回复格式
        newPendingMessages = [{
          role: responseData.from || '系统',
          content: responseData.content || '操作成功'
        }]
      } else {
        // 异常情况：没有返回任何消息
        newPendingMessages = [{
          role: '系统',
          content: '消息发送成功，但暂时没有收到回复，请稍后再试。'
        }]
      }

      setPendingMessages(newPendingMessages)
      pendingMessagesRef.current = newPendingMessages

      // 如果没有待显示的消息，直接结束loading
      if (newPendingMessages.length === 0) {
        setLoading(false)
      }

      if (game_ended || game_status === 'finished') {
        setGameEnded(true)
        setShowGameEndModal(true)
      }
    } catch (error) {
      console.error('Failed to send message:', error)
      setMessages(prev => [...prev, { role: '系统', content: '发送消息失败，请稍后重试', isSystem: true }])
      setLoading(false)
    }
  }

  // 申请线索提示
  const handleRequestClue = async () => {
    if (requestingClue) return
    setRequestingClue(true)

    try {
      const response = await requestClue(sessionId)
      const { new_clues, message } = response.data

      if (new_clues && new_clues.length > 0) {
        setClues(prev => [...prev, ...new_clues])
        setClueModalData({
          title: '🎁 获得新线索！',
          content: (
            <div className="text-gray-300">
              {new_clues.map((clue, index) => (
                <div key={index} className="mb-3 p-3 bg-dark-700/50 rounded-lg">
                  <div className="text-xs opacity-70 mb-1">{clue.type}</div>
                  <div>{clue.content}</div>
                </div>
              ))}
            </div>
          )
        })
        setShowClueModal(true)
      } else {
        setClueModalData({
          title: '💡 线索提示',
          content: <div className="text-gray-300">{message || '暂时无法获取线索提示'}</div>
        })
        setShowClueModal(true)
      }
    } catch (error) {
      console.error('Failed to request clue:', error)
      const errorMsg = error.response?.data?.msg || error.response?.data?.message || '申请线索失败，请稍后重试'
      setClueModalData({
        title: '❌ 错误',
        content: <div className="text-gray-300">{errorMsg}</div>
      })
      setShowClueModal(true)
    } finally {
      setRequestingClue(false)
    }
  }

  // 指认凶手
  const handleAccuse = async (suspectId) => {
    if (window.confirm('你确定要指认他是凶手吗？一旦提交将无法更改！')) {
      try {
        const reason = prompt('请输入你的推理理由：')
        if (!reason) return

        await api.post('/game/accuse', {
          session_id: sessionId,
          suspect_id: suspectId,
          reason: reason
        })
        navigate(`/report/${sessionId}`)
      } catch (error) {
        console.error('Failed to accuse:', error)
        alert('指认失败，请稍后重试')
      }
    }
  }

  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60)
    const secs = seconds % 60
    return `${mins}:${secs.toString().padStart(2, '0')}`
  }

  // 倒计时小于5分钟（300秒）时显示红色闪烁效果
  const isLowTime = gameStatus.remaining_time < 300 && gameStatus.remaining_time > 0
  // 倒计时小于2分钟（120秒）时显示快速闪烁效果
  const isVeryLowTime = gameStatus.remaining_time < 120 && gameStatus.remaining_time > 0

  return (
    <div className="w-full h-full flex flex-col relative">
      {/* 线索提示模态框 */}
      {showClueModal && (
        <Modal
          title={clueModalData.title}
          onClose={() => setShowClueModal(false)}
        >
          {clueModalData.content}
        </Modal>
      )}

      {/* 游戏结束模态框 */}
      {showGameEndModal && (
        <div className="absolute inset-0 bg-black/70 flex items-center justify-center z-50">
          <div className="bg-dark-800 border border-white/20 rounded-xl p-8 max-w-md mx-4">
            <h2 className="text-2xl font-bold text-neon-orange mb-4">⏰ 游戏已结束</h2>
            <p className="text-gray-300 mb-6">
              {gameStatus.remaining_time <= 0
                ? '时间已耗尽！'
                : '已达到最大轮次！'}
              你必须立刻指认凶手。
            </p>
            <button
              onClick={() => setShowGameEndModal(false)}
              className="w-full py-3 bg-cta hover:bg-cta/80 rounded-lg font-semibold transition-colors"
            >
              去指认凶手
            </button>
          </div>
        </div>
      )}

      {/* 顶部状态栏 */}
      <div className="h-16 glass border-b border-white/10 px-6 flex items-center justify-between">
        <div className="flex items-center gap-4">
          <h1 className="text-xl font-bold neon-text-blue">AI 剧本杀</h1>
          <div className="flex gap-6">
            <div className={`text-gray-300 ${isVeryLowTime ? 'animate-pulse' : isLowTime ? 'animate-pulse' : ''}`}>
              ⏱️ 剩余时间: <span className={`font-semibold ${isVeryLowTime ? 'text-red-500' : isLowTime ? 'text-red-500' : 'text-neon-orange'}`} style={{
                animation: isVeryLowTime ? 'fastBlink 0.5s infinite' : isLowTime ? 'blink 1s infinite' : 'none'
              }}>
                {formatTime(gameStatus.remaining_time)}
              </span>
            </div>
            <div className="text-gray-300">
              🎯 当前轮次: <span className="text-neon-blue font-semibold">{gameStatus.current_round}/{gameStatus.max_round}</span>
            </div>
          </div>
        </div>
        <button
          onClick={() => navigate('/')}
          className="px-4 py-2 bg-dark-700 hover:bg-dark-600 rounded-lg transition-colors"
        >
          返回首页
        </button>
      </div>

      {/* 主内容区 - 三栏布局 */}
      <div className="flex-1 flex overflow-hidden">
        {/* 左侧 - 嫌疑人列表 */}
        <div className="w-64 glass border-r border-white/10 p-4 overflow-y-auto">
          <h2 className="text-lg font-semibold mb-4 neon-text-blue">嫌疑人列表</h2>
          <div className="space-y-3">
            {suspects.map(suspect => (
              <div
                key={suspect.id}
                onClick={() => !gameEnded && handleSuspectSelect(suspect)}
                className={`p-3 rounded-lg cursor-pointer transition-all ${
                  selectedSuspect?.id === suspect.id
                    ? 'bg-primary/30 border border-primary shadow-neon-blue'
                    : 'bg-dark-700/50 hover:bg-dark-700'
                } ${gameEnded ? 'opacity-70' : ''}`}
              >
                <div className="flex items-center gap-3">
                  <span className="text-2xl">{suspect.avatar}</span>
                  <div>
                    <div className="font-medium">{suspect.name}</div>
                    <div className="text-xs text-gray-400">{suspect.identity}</div>
                  </div>
                </div>
                <button
                  onClick={(e) => {
                    e.stopPropagation()
                    handleAccuse(suspect.id)
                  }}
                  className="mt-2 w-full py-1 bg-cta/80 hover:bg-cta text-xs rounded transition-colors"
                >
                  指认凶手
                </button>
              </div>
            ))}
          </div>
        </div>

        {/* 中间 - 对话区 */}
        <div className="flex-1 flex flex-col">
          <div className="flex-1 p-6 overflow-y-auto">
            <div className="space-y-4 max-w-3xl mx-auto">
              {messages.map((msg, index) => (
                <div
                  key={index}
                  className={`message-enter flex ${
                    msg.isUser ? 'justify-end' : 'justify-start'
                  }`}
                >
                  <div
                    className={`max-w-[80%] rounded-lg p-4 ${
                      msg.isUser
                        ? 'bg-primary/70 text-white rounded-tr-none'
                        : msg.isSystem
                        ? 'bg-dark-700/80 text-gray-200 rounded-tl-none border border-white/10'
                        : 'bg-dark-800/80 text-white rounded-tl-none border border-white/10'
                    }`}
                  >
                    <div className="text-xs opacity-70 mb-1">{msg.role}</div>
                    <div className="whitespace-pre-wrap">{msg.content}</div>
                  </div>
                </div>
              ))}

              {/* 打字机效果消息 - 每次只渲染当前正在打的一条 */}
              {typingIndex < pendingMessages.length && (
                <TypewriterMessage
                  key={`pending-${typingIndex}-${pendingMessages[typingIndex].role}-${pendingMessages[typingIndex].content?.slice(0, 20) || 'empty'}`}
                  from={pendingMessages[typingIndex].role}
                  content={pendingMessages[typingIndex].content}
                  onComplete={handleTypewriterComplete}
                  startDelay={typingIndex > 0 ? 500 : 0}
                />
              )}

              {loading && pendingMessages.length === 0 && (
                <div className="flex justify-start">
                  <div className="bg-dark-800/80 text-white rounded-lg p-4 rounded-tl-none border border-white/10">
                    <div className="text-xs opacity-70 mb-1">对方正在输入...</div>
                    <div className="flex gap-1">
                      <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce"></div>
                      <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
                      <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0.4s' }}></div>
                    </div>
                  </div>
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>
          </div>

          {/* 输入框 */}
          <div className="p-4 border-t border-white/10 glass relative">
            {showEveryoneHint && (
              <div className="absolute bottom-full left-1/2 transform -translate-x-1/2 mb-2 bg-neon-blue/20 text-neon-blue px-4 py-2 rounded-lg text-sm">
                💡 这条消息将发送给所有嫌疑人
              </div>
            )}
            <form onSubmit={handleSendMessage} className="max-w-3xl mx-auto relative">
              <div className="flex gap-3">
                <div className="flex-1 relative">
                  <input
                    ref={inputRef}
                    type="text"
                    value={input}
                    onChange={handleInputChange}
                    placeholder={gameEnded ? "游戏已结束，请指认凶手" : "输入你想说的话，@某人可以向他提问..."}
                    className="w-full px-4 py-3 bg-dark-700 border border-white/20 rounded-lg focus:outline-none focus:border-primary text-white disabled:opacity-50"
                    disabled={loading || gameEnded}
                  />
                  {showMentionList && filteredSuspects.length > 0 && (
                    <div className="absolute bottom-full left-0 right-0 mb-2 bg-dark-800 border border-white/20 rounded-lg overflow-hidden shadow-xl z-50">
                      {filteredSuspects.map((suspect, index) => (
                        <div
                          key={suspect.id}
                          onClick={() => handleMentionSelect(suspect)}
                          className={`px-4 py-3 cursor-pointer hover:bg-dark-700 transition-colors ${
                            index === 0 ? 'border-t-0' : 'border-t border-white/10'
                          }`}
                        >
                          <div className="flex items-center gap-3">
                            <span className="text-2xl">{suspect.avatar}</span>
                            <div>
                              <div className="font-medium text-white">{suspect.name}</div>
                              <div className="text-xs text-gray-400">{suspect.identity}</div>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
                <button
                  type="submit"
                  disabled={loading || !input.trim() || gameEnded}
                  className="px-6 py-3 bg-primary hover:bg-primary/80 rounded-lg transition-colors disabled:opacity-50"
                >
                  发送
                </button>
              </div>
            </form>
          </div>
        </div>

        {/* 右侧 - 线索面板 */}
        <div className="w-80 glass border-l border-white/10 p-4 overflow-y-auto flex flex-col">
          <h2 className="text-lg font-semibold mb-4 neon-text-orange">已收集线索 <span className="text-sm text-gray-400">({clues.length})</span></h2>

          {/* 申请线索提示按钮 */}
          <button
            onClick={handleRequestClue}
            disabled={requestingClue}
            className="w-full py-2 mb-4 bg-gradient-to-r from-neon-orange/20 to-neon-blue/20 hover:from-neon-orange/30 hover:to-neon-blue/30 border border-neon-orange/50 rounded-lg text-sm font-medium text-neon-orange transition-all disabled:opacity-50"
          >
            {requestingClue ? '申请中...' : '🎁 申请线索提示'}
          </button>

          {/* 标签页切换 */}
          <div className="flex gap-2 mb-4">
            <button
              onClick={() => setClueTab('all')}
              className={`flex-1 px-3 py-1.5 rounded-lg text-sm transition-all ${
                clueTab === 'all' ? 'bg-primary text-white' : 'bg-dark-700/50 text-gray-400 hover:bg-dark-700'
              }`}
            >
              全部
            </button>
            <button
              onClick={() => setClueTab('evidence')}
              className={`flex-1 px-3 py-1.5 rounded-lg text-sm transition-all ${
                clueTab === 'evidence' ? 'bg-primary text-white' : 'bg-dark-700/50 text-gray-400 hover:bg-dark-700'
              }`}
            >
              物证
            </button>
            <button
              onClick={() => setClueTab('testimony')}
              className={`flex-1 px-3 py-1.5 rounded-lg text-sm transition-all ${
                clueTab === 'testimony' ? 'bg-primary text-white' : 'bg-dark-700/50 text-gray-400 hover:bg-dark-700'
              }`}
            >
              证词
            </button>
          </div>

          {/* 搜索框 */}
          <div className="mb-4">
            <input
              type="text"
              value={clueSearch}
              onChange={(e) => setClueSearch(e.target.value)}
              placeholder="搜索线索..."
              className="w-full px-3 py-2 bg-dark-700 border border-white/20 rounded-lg text-sm text-white placeholder-gray-500 focus:outline-none focus:border-primary"
            />
          </div>

          {/* 线索列表 */}
          <div className="flex-1 space-y-3 overflow-y-auto">
            {(() => {
              const filteredClues = clues.filter(clue => {
                if (clueTab === 'evidence' && clue.type !== '物证') return false
                if (clueTab === 'testimony' && clue.type !== '证词') return false

                if (clueSearch) {
                  const searchLower = clueSearch.toLowerCase()
                  const clueText = `${clue.content} ${clue.location}`.toLowerCase()
                  return clueText.includes(searchLower)
                }

                return true
              })

              return filteredClues.map(clue => {
                const isNew = !readClueIds.has(clue.id)
                const isKey = clue.is_key === true

                return (
                  <div
                    key={clue.id}
                    onClick={() => {
                      setReadClueIds(prev => new Set([...prev, clue.id]))
                    }}
                    className={`p-3 rounded-lg transition-all cursor-pointer ${
                      isKey
                        ? 'bg-dark-700/50 border-2 border-yellow-500/60 shadow-lg shadow-yellow-500/10'
                        : 'bg-dark-700/50 border border-white/10 hover:border-cta/50'
                    }`}
                  >
                    <div className="flex items-center justify-between mb-1">
                      <div className="flex items-center gap-2">
                        <span className={`text-xs px-2 py-0.5 rounded ${
                          clue.type === '物证' ? 'bg-cta/20 text-cta' : 'bg-primary/20 text-primary'
                        }`}>
                          {clue.type}
                        </span>
                        {isNew && (
                          <span className="text-xs px-1.5 py-0.5 bg-red-500/20 text-red-400 rounded">新</span>
                        )}
                        {isKey && (
                          <span className="text-xs px-1.5 py-0.5 bg-yellow-500/20 text-yellow-400 rounded">关键</span>
                        )}
                      </div>
                    </div>
                    {clue.location && (
                      <div className="text-xs text-gray-400 mb-1">{clue.location}</div>
                    )}
                    <div className="text-sm text-gray-200">{clue.content}</div>
                  </div>
                )
              })
            })()}
          </div>

          {(() => {
            const filteredCount = clues.filter(clue => {
              if (clueTab === 'evidence' && clue.type !== '物证') return false
              if (clueTab === 'testimony' && clue.type !== '证词') return false
              if (clueSearch) {
                const searchLower = clueSearch.toLowerCase()
                const clueText = `${clue.content} ${clue.location}`.toLowerCase()
                return clueText.includes(searchLower)
              }
              return true
            }).length

            return filteredCount === 0 && (
              <div className="text-center text-gray-500 mt-10">
                {clueSearch ? '没有找到匹配的线索' : '暂无线索，快去对话搜证吧！'}
              </div>
            )
          })()}
        </div>
      </div>
    </div>
  )
}

export default Game
