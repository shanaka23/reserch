import './globals.css';
import { Inter } from 'next/font/google';

const inter = Inter({ subsets: ['latin'], variable: '--font-inter' });

export const metadata = {
  title: 'CSE AI Portfolio',
  description: 'AI-Powered Stock Prediction & Portfolio Management',
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body className={`${inter.variable} font-sans min-h-screen`}>
        {/* Main Content Wrapper */}
        <div className="relative">
          <div className="absolute inset-0 bg-[url('/grid.svg')] opacity-[0.02] pointer-events-none"></div>
          {children}
        </div>
      </body>
    </html>
  );
}
