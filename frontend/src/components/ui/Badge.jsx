const variants = {
  neutre: 'badge-neutral',
  gain: 'badge-gain',
  loss: 'badge-loss',
  warn: 'badge-warn',
  info: 'badge-info',
}

export default function Badge({ variant = 'neutre', children }) {
  return <span className={`badge ${variants[variant] || variants.neutre}`}>{children}</span>
}
