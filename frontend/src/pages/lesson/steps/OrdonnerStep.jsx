import { ArrowDown, ArrowUp } from 'lucide-react'

export default function OrdonnerStep({ step, value, onChange }) {
  function move(index, offset) {
    const target = index + offset
    if (target < 0 || target >= value.length) return
    const next = [...value]
    const displaced = next[index]
    next[index] = next[target]
    next[target] = displaced
    onChange(next)
  }

  return (
    <div className="lesson-step-body">
      <h1>{step.enonce}</h1>
      <ol className="lesson-order-list" aria-label="Réorganiser les éléments">
        {value.map((elementIndex, index) => (
          <li className="lesson-order-item" key={`${elementIndex}-${index}`}>
            <span>{step.elements[elementIndex]}</span>
            <span className="lesson-order-controls">
              <button
                type="button"
                className="btn btn-ghost"
                aria-label={`Monter ${step.elements[elementIndex]}`}
                disabled={index === 0}
                onClick={() => move(index, -1)}
              >
                <ArrowUp size={16} aria-hidden="true" />
              </button>
              <button
                type="button"
                className="btn btn-ghost"
                aria-label={`Descendre ${step.elements[elementIndex]}`}
                disabled={index === value.length - 1}
                onClick={() => move(index, 1)}
              >
                <ArrowDown size={16} aria-hidden="true" />
              </button>
            </span>
          </li>
        ))}
      </ol>
    </div>
  )
}
