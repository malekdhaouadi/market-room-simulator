import { useContext } from 'react'
import ToastContext from './toast-context'

export default function useToast() {
  const context = useContext(ToastContext)
  if (!context) throw new Error('useToast doit être utilisé dans ToastProvider')
  return context
}
