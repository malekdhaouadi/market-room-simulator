import { useEffect, useRef, useState } from 'react'
import {
  CandlestickSeries,
  ColorType,
  createChart,
  HistogramSeries,
  LineStyle,
  LineSeries,
} from 'lightweight-charts'
import ErrorState from '../ui/ErrorState'
import '../ui/chart.css'
import { resolveColor } from '../../utils/cssColor'

const EMPTY_OVERLAYS = Object.freeze({})

function chartTime(value) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return null
  return date.toISOString().slice(0, 10)
}

function isFiniteValue(value) {
  return value !== null && value !== undefined && Number.isFinite(Number(value))
}

function lineData(points, valueKey = 'valeur') {
  return (points || [])
    .filter((point) => isFiniteValue(point?.[valueKey]))
    .map((point) => ({ time: chartTime(point.date), value: Number(point[valueKey]) }))
    .filter((point) => point.time)
    .sort((first, second) => first.time.localeCompare(second.time))
}

export default function CandleChart({ candles = [], overlays = EMPTY_OVERLAYS }) {
  const containerRef = useRef(null)
  const chartRef = useRef(null)
  const seriesRef = useRef(null)
  const [chartError, setChartError] = useState(false)
  const [retryCount, setRetryCount] = useState(0)

  function applyTheme() {
    const series = seriesRef.current
    const chart = chartRef.current
    if (!series || !chart) return
    try {
      const fontFamily = getComputedStyle(document.documentElement).getPropertyValue('--font-mono').trim()
      chart.applyOptions({
        layout: {
          background: { type: ColorType.Solid, color: resolveColor('--surface') },
          textColor: resolveColor('--text-dim'),
          fontFamily,
        },
        grid: {
          vertLines: { color: resolveColor('--chart-grid') },
          horzLines: { color: resolveColor('--chart-grid') },
        },
        rightPriceScale: { borderColor: resolveColor('--border') },
        timeScale: { borderColor: resolveColor('--border') },
        crosshair: {
          vertLine: { color: resolveColor('--border-strong') },
          horzLine: { color: resolveColor('--border-strong') },
        },
      })
      series.candles.applyOptions({
        upColor: resolveColor('--success'),
        downColor: resolveColor('--danger'),
        borderUpColor: resolveColor('--success'),
        borderDownColor: resolveColor('--danger'),
        wickUpColor: resolveColor('--success'),
        wickDownColor: resolveColor('--danger'),
      })
      series.volume.applyOptions({ color: resolveColor('--chart-volume') })
      series.ma20.applyOptions({ color: resolveColor('--sceptre') })
      series.ma50.applyOptions({ color: resolveColor('--cerulean-dark') })
      series.bollingerHigh.applyOptions({ color: resolveColor('--soil') })
      series.bollingerMiddle.applyOptions({ color: resolveColor('--soil') })
      series.bollingerLow.applyOptions({ color: resolveColor('--soil') })
    } catch (error) {
      console.error('Impossible de mettre à jour le thème du graphique.', error)
      window.setTimeout(() => setChartError(true), 0)
    }
  }

  useEffect(() => {
    const container = containerRef.current
    if (!container) return undefined

    let chart
    let themeObserver
    let observer
    try {
      const fontFamily = getComputedStyle(document.documentElement).getPropertyValue('--font-mono').trim()
      chart = createChart(container, {
        width: Math.max(container.clientWidth, 1),
        height: 340,
        layout: {
          background: { type: ColorType.Solid, color: resolveColor('--surface') },
          textColor: resolveColor('--text-dim'),
          fontFamily,
          fontSize: 11,
        },
        grid: {
          vertLines: { color: resolveColor('--chart-grid') },
          horzLines: { color: resolveColor('--chart-grid') },
        },
        rightPriceScale: {
          borderColor: resolveColor('--border'),
          scaleMargins: { top: 0.08, bottom: 0.24 },
        },
        timeScale: { borderColor: resolveColor('--border'), timeVisible: false, secondsVisible: false },
        crosshair: {
          vertLine: { color: resolveColor('--border-strong') },
          horzLine: { color: resolveColor('--border-strong') },
        },
      })

      const candlesSeries = chart.addSeries(CandlestickSeries, {
        upColor: resolveColor('--success'),
        downColor: resolveColor('--danger'),
        borderUpColor: resolveColor('--success'),
        borderDownColor: resolveColor('--danger'),
        wickUpColor: resolveColor('--success'),
        wickDownColor: resolveColor('--danger'),
        lastValueVisible: true,
        priceLineVisible: true,
      })
      const volumeSeries = chart.addSeries(HistogramSeries, {
        priceScaleId: 'volume',
        priceFormat: { type: 'volume' },
        color: resolveColor('--chart-volume'),
        lastValueVisible: false,
        priceLineVisible: false,
      })
      chart.priceScale('volume').applyOptions({
        scaleMargins: { top: 0.82, bottom: 0 },
        visible: false,
      })

      const lineOptions = { lineWidth: 1, priceLineVisible: false, lastValueVisible: false }
      seriesRef.current = {
        candles: candlesSeries,
        volume: volumeSeries,
        ma20: chart.addSeries(LineSeries, { ...lineOptions, color: resolveColor('--sceptre') }),
        ma50: chart.addSeries(LineSeries, { ...lineOptions, color: resolveColor('--cerulean-dark') }),
        bollingerHigh: chart.addSeries(LineSeries, {
          ...lineOptions,
          color: resolveColor('--soil'),
          lineStyle: LineStyle.Dashed,
        }),
        bollingerMiddle: chart.addSeries(LineSeries, {
          ...lineOptions,
          color: resolveColor('--soil'),
          lineStyle: LineStyle.Dashed,
        }),
        bollingerLow: chart.addSeries(LineSeries, {
          ...lineOptions,
          color: resolveColor('--soil'),
          lineStyle: LineStyle.Dashed,
        }),
      }
      chartRef.current = chart
      applyTheme()

      themeObserver = new MutationObserver(applyTheme)
      themeObserver.observe(document.documentElement, { attributes: true, attributeFilter: ['class', 'style'] })

      observer = new ResizeObserver((entries) => {
        const width = Math.floor(entries[0]?.contentRect.width || 0)
        if (width > 0) chart.applyOptions({ width })
      })
      observer.observe(container)
    } catch (error) {
      console.error('Impossible de créer le graphique.', error)
      observer?.disconnect()
      themeObserver?.disconnect()
      chart?.remove()
      chartRef.current = null
      seriesRef.current = null
      window.setTimeout(() => setChartError(true), 0)
      return undefined
    }

    return () => {
      observer?.disconnect()
      themeObserver?.disconnect()
      chart.remove()
      chartRef.current = null
      seriesRef.current = null
    }
  }, [retryCount])

  useEffect(() => {
    const series = seriesRef.current
    if (!series) return
    const chartCandles = candles
      .filter((candle) => (
        isFiniteValue(candle.ouverture)
        && isFiniteValue(candle.haut)
        && isFiniteValue(candle.bas)
        && isFiniteValue(candle.cloture)
      ))
      .map((candle) => ({
        time: chartTime(candle.date),
        open: Number(candle.ouverture),
        high: Number(candle.haut),
        low: Number(candle.bas),
        close: Number(candle.cloture),
      }))
      .filter((candle) => candle.time)
      .sort((first, second) => first.time.localeCompare(second.time))

    series.candles.setData(chartCandles)
    series.volume.setData(candles
      .filter((candle) => isFiniteValue(candle.volume))
      .map((candle) => ({
        time: chartTime(candle.date),
        value: Number(candle.volume),
      }))
      .filter((candle) => candle.time)
      .sort((first, second) => first.time.localeCompare(second.time)))
    chartRef.current?.timeScale().fitContent()
  }, [candles])

  useEffect(() => {
    const series = seriesRef.current
    if (!series) return
    series.ma20.setData(lineData(overlays.ma20))
    series.ma50.setData(lineData(overlays.ma50))
    series.bollingerHigh.setData(lineData(overlays.bollinger, 'haut'))
    series.bollingerMiddle.setData(lineData(overlays.bollinger, 'milieu'))
    series.bollingerLow.setData(lineData(overlays.bollinger, 'bas'))
  }, [overlays])

  function retryChart() {
    setChartError(false)
    setRetryCount((current) => current + 1)
  }

  return (
    <div className={`candle-chart-frame${chartError ? ' has-error' : ''}`}>
      <div
        ref={containerRef}
        className="candle-chart"
        role="img"
        aria-label="Graphique en chandeliers avec volume et indicateurs techniques"
      />
      {chartError && (
        <div className="candle-chart-error">
          <ErrorState message="Graphique indisponible" onRetry={retryChart} />
        </div>
      )}
    </div>
  )
}
