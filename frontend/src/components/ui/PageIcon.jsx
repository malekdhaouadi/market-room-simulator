import SpriteAnimation from '../../animations/SpriteAnimation'
import useReducedMotion from '../../animations/useReducedMotion'

export default function PageIcon({ sprite, size = 72, className = '' }) {
  const reduced = useReducedMotion()
  return (
    <div
      className={`page-icon-float${reduced ? ' no-float' : ''}${className ? ' ' + className : ''}`}
      aria-hidden="true"
    >
      <SpriteAnimation sprite={sprite} frame={0} size={size} alt="" />
    </div>
  )
}
