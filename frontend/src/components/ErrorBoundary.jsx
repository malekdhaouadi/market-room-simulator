import { Component } from 'react'
import ErrorState from './ui/ErrorState'

export default class ErrorBoundary extends Component {
  state = { hasError: false }

  static getDerivedStateFromError() {
    return { hasError: true }
  }

  componentDidCatch(error, info) {
    console.error('Erreur de rendu dans une page Kairo.', error, info)
  }

  render() {
    if (this.state.hasError) {
      return (
        <ErrorState
          message="Cette page n’a pas pu être affichée."
          onRetry={() => window.location.reload()}
          retryLabel="Recharger la page"
        />
      )
    }
    return this.props.children
  }
}
