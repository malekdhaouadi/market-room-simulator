export function isRiskConfirmation(error) {
  return error?.response?.status === 409
    && error.config?.url?.replace(/\/+$/, '').endsWith('/orders')
}

export function extractError(error) {
  if (!error?.response) return 'Serveur injoignable'
  if (isRiskConfirmation(error)) {
    return error.response.data?.detail?.message || 'Confirmation du risque requise avant de passer cet ordre.'
  }
  const detail = error.response.data?.detail
  if (typeof detail === 'string') return detail
  if (detail && !Array.isArray(detail) && typeof detail.message === 'string') return detail.message
  if (Array.isArray(detail)) {
    return detail.map((item) => {
      const field = Array.isArray(item.loc) ? item.loc.filter((part) => part !== 'body').join('.') : ''
      return field ? `${field} : ${item.msg || 'Valeur invalide'}` : item.msg || 'Valeur invalide'
    }).join(' ; ')
  }
  return error.response.data?.message || 'Une erreur est survenue. Veuillez réessayer.'
}
