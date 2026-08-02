import React from 'react'

export default function SeverityGauge({ score = 0, size = 40, strokeWidth = 6, colors }) {
  const radius = (size - strokeWidth) / 2
  const circumference = 2 * Math.PI * radius
  const clamped = Math.max(0, Math.min(100, score))
  const offset = circumference - (clamped / 100) * circumference
  const color =
    (colors && colors[clamped >= 75 ? 'critical' : clamped >= 50 ? 'high' : clamped >= 25 ? 'medium' : 'low']) ||
    '#94a3b8'

  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} aria-hidden="true">
      <g transform={`translate(${size / 2}, ${size / 2})`}>
        <circle
          r={radius}
          fill="transparent"
          stroke="#e6e6e6"
          strokeWidth={strokeWidth}
          strokeLinecap="round"
        />
        <circle
          r={radius}
          fill="transparent"
          stroke={color}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={`${circumference} ${circumference}`}
          strokeDashoffset={offset}
          transform="rotate(-90)"
        />
        <text
          x="0"
          y="2"
          textAnchor="middle"
          fontSize={10}
          fontWeight="700"
          fill="#0f172a"
        >
          {Math.round(clamped)}
        </text>
      </g>
    </svg>
  )
}
