import { useMemo, useState } from 'react'
import { ArrowDown, ArrowUp, ArrowUpDown, ChevronLeft, ChevronRight } from 'lucide-react'
import EmptyState from './EmptyState'

export default function DataTable({
  columns,
  rows,
  rowKey = 'id',
  emptyMessage = 'Aucune ligne à afficher.',
  onRowClick,
  pageSize,
}) {
  const [sort, setSort] = useState({ key: null, direction: 'asc' })
  const [page, setPage] = useState(0)
  const sortedRows = useMemo(() => {
    if (!sort.key) return rows
    const column = columns.find((item) => item.key === sort.key)
    if (!column) return rows
    return [...rows].sort((a, b) => {
      const first = column.sortValue ? column.sortValue(a) : a[column.key]
      const second = column.sortValue ? column.sortValue(b) : b[column.key]
      const comparison = typeof first === 'number' && typeof second === 'number'
        ? first - second
        : String(first ?? '').localeCompare(String(second ?? ''), 'fr-FR', { numeric: true })
      return sort.direction === 'asc' ? comparison : -comparison
    })
  }, [rows, columns, sort])
  const paginationEnabled = Number.isInteger(pageSize) && pageSize > 0
  const pageCount = paginationEnabled ? Math.ceil(sortedRows.length / pageSize) : 1
  const currentPage = Math.min(page, Math.max(pageCount - 1, 0))
  const visibleRows = paginationEnabled
    ? sortedRows.slice(currentPage * pageSize, (currentPage + 1) * pageSize)
    : sortedRows

  function toggleSort(key) {
    setPage(0)
    setSort((current) => ({
      key,
      direction: current.key === key && current.direction === 'asc' ? 'desc' : 'asc',
    }))
  }

  return (
    <div className="table-scroll">
      <table className="table">
        <thead>
          <tr>
            {columns.map((column) => {
              const isSorted = sort.key === column.key
              const Icon = !isSorted ? ArrowUpDown : sort.direction === 'asc' ? ArrowUp : ArrowDown
              return (
                <th className={column.numeric ? 'numeric' : ''} key={column.key} scope="col">
                  {column.sortable === false ? column.label : (
                    <button className="table-sort" type="button" onClick={() => toggleSort(column.key)}>
                      {column.label}
                      <Icon size={13} aria-hidden="true" />
                    </button>
                  )}
                </th>
              )
            })}
          </tr>
        </thead>
        <tbody>
          {visibleRows.map((row, index) => (
            <tr
              className={onRowClick ? 'table-row-clickable' : ''}
              key={row[rowKey] ?? index}
              tabIndex={onRowClick ? 0 : undefined}
              onClick={(event) => {
                if (!onRowClick || event.target.closest('button, a, input')) return
                onRowClick(row)
              }}
              onKeyDown={(event) => {
                if (
                  onRowClick
                  && !event.target.closest('button, a, input')
                  && (event.key === 'Enter' || event.key === ' ')
                ) {
                  event.preventDefault()
                  onRowClick(row)
                }
              }}
            >
              {columns.map((column) => (
                <td className={column.numeric ? 'num numeric' : ''} key={column.key}>
                  {column.render ? column.render(row) : row[column.key] ?? '—'}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {!rows.length && <EmptyState description={emptyMessage} />}
      {paginationEnabled && pageCount > 1 && (
        <nav className="table-pagination" aria-label="Pagination du tableau">
          <span>
            <span className="num">{currentPage * pageSize + 1}</span>
            {'–'}
            <span className="num">{Math.min((currentPage + 1) * pageSize, sortedRows.length)}</span>
            {' sur '}
            <span className="num">{sortedRows.length}</span>
          </span>
          <button
            className="btn btn-ghost"
            type="button"
            aria-label="Page précédente"
            disabled={currentPage === 0}
            onClick={() => setPage(currentPage - 1)}
          >
            <ChevronLeft size={18} aria-hidden="true" />
          </button>
          <button
            className="btn btn-ghost"
            type="button"
            aria-label="Page suivante"
            disabled={currentPage >= pageCount - 1}
            onClick={() => setPage(currentPage + 1)}
          >
            <ChevronRight size={18} aria-hidden="true" />
          </button>
        </nav>
      )}
    </div>
  )
}
