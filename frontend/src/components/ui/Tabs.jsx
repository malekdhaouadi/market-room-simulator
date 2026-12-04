export default function Tabs({ tabs, value, onChange, label = 'Sections' }) {
  return (
    <div className="tabs" role="tablist" aria-label={label}>
      {tabs.map((tab) => {
        const key = typeof tab === 'string' ? tab : tab.value
        const text = typeof tab === 'string' ? tab : tab.label
        return (
          <button
            key={key}
            id={`tab-${key}`}
            className={`tab${value === key ? ' is-active' : ''}`}
            type="button"
            role="tab"
            aria-selected={value === key}
            onClick={() => onChange(key)}
          >
            {text}
          </button>
        )
      })}
    </div>
  )
}
