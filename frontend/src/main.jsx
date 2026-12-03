import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import CommerceRouter from './commerce-router'
import './commerce.css'

createRoot(document.getElementById('root')).render(<StrictMode><CommerceRouter /></StrictMode>)
