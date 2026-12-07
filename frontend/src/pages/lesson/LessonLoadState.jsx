export default function LessonLoadState({ loading, message, onRetry, onReturn }) {
  if (loading) {
    return (
      <main className="lesson-shell lesson-loading">
        <div className="lesson-loading-card"><span /><span /><span /></div>
      </main>
    )
  }

  return (
    <main className="lesson-shell lesson-error-screen">
      <section className="lesson-result-card" role="alert">
        <h1>Impossible d’ouvrir cette leçon</h1>
        <p>{message || 'Cette leçon est introuvable.'}</p>
        <button type="button" className="btn btn-primary" onClick={onRetry}>Réessayer</button>
        <button type="button" className="btn btn-ghost" onClick={onReturn}>Retour à la carte</button>
      </section>
    </main>
  )
}
