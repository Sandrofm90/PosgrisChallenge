import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import App from './App.jsx'
import RouteForm from './components/RouteForm.jsx'
import RouteList from './components/RouteList.jsx'
import RouteDetail from './components/RouteDetail.jsx'
import ImportGpx from './components/ImportGpx.jsx'

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <BrowserRouter>
      <App>
        <Routes>
          <Route path="/" element={<RouteList />} />
          <Route path="/create" element={<RouteForm />} />
          <Route path="/import" element={<ImportGpx />} />
          <Route path="/routes/:id" element={<RouteDetail />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </App>
    </BrowserRouter>
  </React.StrictMode>
)
