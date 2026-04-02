import { BrowserRouter as Router, Routes, Route } from 'react-router-dom'
import Home from './pages/Home'
import Game from './pages/Game'
import Report from './pages/Report'
import './App.css'

function App() {
  return (
    <Router>
      <div className="w-screen h-screen overflow-hidden bg-dark-900">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/game/:sessionId" element={<Game />} />
          <Route path="/report/:sessionId" element={<Report />} />
        </Routes>
      </div>
    </Router>
  )
}

export default App
