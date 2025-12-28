"use client";
import { Chart as ChartJS, ArcElement, Tooltip, Legend } from 'chart.js';
import { Doughnut } from 'react-chartjs-2';

ChartJS.register(ArcElement, Tooltip, Legend);

export default function PortfolioChart({ allocation }) {
    const assets = Object.keys(allocation);
    const weights = Object.values(allocation);

    const colors = [
        '#3B82F6', // Blue
        '#10B981', // Emerald
        '#F59E0B', // Amber
        '#8B5CF6', // Violet
        '#EC4899', // Pink
    ];

    const data = {
        labels: assets,
        datasets: [
            {
                label: 'Allocation %',
                data: weights,
                backgroundColor: colors,
                borderColor: '#1e293b', // Match surface background
                borderWidth: 2,
                hoverOffset: 15
            },
        ],
    };

    const options = {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            legend: {
                position: 'right',
                labels: {
                    color: '#e2e8f0',
                    padding: 20,
                    font: { size: 12 }
                }
            },
            tooltip: {
                backgroundColor: 'rgba(15, 23, 42, 0.9)',
                callbacks: {
                    label: (context) => ` ${context.label}: ${context.raw}%`
                }
            }
        },
        cutout: '70%', // Thinner ring
    };

    return (
        <div className="relative h-full w-full">
            {/* Center Text Overlay */}
            <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
                <div className="text-center">
                    <p className="text-gray-400 text-xs">Assets</p>
                    <p className="text-white text-xl font-bold">{assets.length}</p>
                </div>
            </div>
            <Doughnut data={data} options={options} />
        </div>
    );
}
