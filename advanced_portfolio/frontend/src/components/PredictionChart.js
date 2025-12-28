"use client";
import React from 'react';
import dynamic from 'next/dynamic';

const Chart = dynamic(() => import('react-apexcharts'), { ssr: false });

export default function PredictionChart({ history, forecast, patterns, ticker, metrics }) {
  if (!history || history.length === 0 || !forecast || forecast.length === 0) {
    return (
      <div className="flex items-center justify-center h-full bg-slate-900/50 rounded-2xl border border-white/5 text-gray-500 italic">
        Insufficient data to display prediction chart
      </div>
    );
  }

  const accuracy = metrics ? metrics.accuracy.toFixed(2) : null;
  // 1. Format Historical Data for Candlestick
  // ApexCharts expects: [timestamp, open, high, low, close]
  const candlestickData = history.map(item => ({
    x: new Date(item.Date || item.date).getTime(),
    y: [item.Open, item.High, item.Low, item.Close]
  }));

  // 2. Format Forecast Data for Line Overlay
  // Start line from the last historical point to make it continuous
  const lastHistory = history[history.length - 1];
  const lastDate = new Date(lastHistory.Date || lastHistory.date).getTime();

  const forecastData = forecast.map(item => ({
    x: new Date(item.date).getTime(),
    y: item.price
  }));

  // Add last real point to forecast to bridge the gap
  forecastData.unshift({
    x: lastDate,
    y: lastHistory.Close
  });

  // 3. Annotations for Patterns
  const annotations = patterns.map(p => ({
    x: new Date(p.Date).getTime(),
    borderColor: '#775DD0',
    label: {
      borderColor: '#775DD0',
      style: {
        color: '#fff',
        background: '#775DD0',
      },
      text: p.Pattern,
    }
  }));

  const series = [
    {
      name: 'Historical',
      type: 'candlestick',
      data: candlestickData
    },
    {
      name: 'Forecast (6 Months)',
      type: 'line',
      data: forecastData
    }
  ];

  const options = {
    chart: {
      type: 'line', // Hybrid chart
      height: 350,
      foreColor: '#ccc',
      toolbar: {
        show: true
      }
    },
    title: {
      text: `${ticker} Price History & Forecast`,
      align: 'left'
    },
    xaxis: {
      type: 'datetime',
      tooltip: {
        enabled: true
      }
    },
    yaxis: {
      tooltip: {
        enabled: true
      }
    },
    annotations: {
      xaxis: annotations
    },
    stroke: {
      width: [1, 3],
      colors: ['#008FFB', '#00E396'] // Candlestick border, Line color
    },
    colors: ['#008FFB', '#00E396'],
    tooltip: {
      theme: 'dark'
    }
  };

  return (
    <div className="w-full h-full bg-slate-900/40 p-4 rounded-2xl border border-white/5">
      <div className="flex justify-between items-center mb-4 px-2">
        <div className="flex items-center gap-3">
          <div className="bg-blue-500/20 px-3 py-1 rounded-lg border border-blue-500/30">
            <span className="text-blue-400 font-bold tracking-wider">{ticker}</span>
          </div>
          <h4 className="text-gray-400 font-medium text-sm">Price Forecast Analysis</h4>
        </div>

        {accuracy && (
          <div className="flex items-center gap-2 bg-emerald-500/10 px-3 py-1 rounded-full border border-emerald-500/20">
            <div className="w-2 h-2 bg-emerald-500 rounded-full animate-pulse"></div>
            <span className="text-xs font-bold text-emerald-400">AI Accuracy: {accuracy}%</span>
          </div>
        )}
      </div>

      <div id="chart" className="text-black">
        <Chart options={options} series={series} type="line" height={350} />
      </div>
    </div>
  );
}
