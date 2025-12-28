"use client";

export default function Sidebar({ activeTab, setActiveTab, darkMode = true }) {
    const menuItems = [
        {
            id: 'dashboard', label: 'Dashboard', icon: (
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z"></path></svg>
            )
        },
        {
            id: 'prediction', label: 'Prediction Engine', icon: (
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M7 12l3-3 3 3 4-4M8 21l4-4 4 4M3 4h18M4 4h16v12a1 1 0 01-1 1H5a1 1 0 01-1-1V4z"></path></svg>
            )
        },
        {
            id: 'portfolio', label: 'Portfolio Gen', icon: (
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M11 3.055A9.001 9.001 0 1020.945 13H11V3.055z"></path><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M20.488 9H15V3.512A9.025 9.001 0 0120.488 9z"></path></svg>
            )
        },
        {
            id: 'analysis', label: 'Market Analysis', icon: (
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"></path></svg>
            )
        },
        {
            id: 'settings', label: 'Settings', icon: (
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"></path><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"></path></svg>
            )
        },




    ];

    return (
        <div className={`w-64 ${darkMode ? 'bg-slate-800 border-white/5' : 'bg-white border-gray-200'} border-r flex flex-col h-screen fixed left-0 top-0 transition-colors duration-300`}>
            <div className="p-6">
                <h1 className={`text-xl font-bold ${darkMode ? 'text-white' : 'text-gray-900'} tracking-wider flex items-center gap-2`}>
                    <span className="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center">AI</span>
                    CSE PRO
                </h1>
            </div>

            <nav className="flex-1 px-4 space-y-2 mt-4">
                {menuItems.map((item) => (
                    <button
                        key={item.id}
                        onClick={() => setActiveTab(item.id)}
                        className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-200 ${activeTab === item.id
                            ? 'bg-blue-600/10 text-blue-400 border border-blue-600/20'
                            : darkMode
                                ? 'text-gray-400 hover:bg-white/5 hover:text-white'
                                : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'
                            } `}
                    >
                        {item.icon}
                        <span className="font-medium text-sm">{item.label}</span>
                    </button>
                ))}
            </nav>

            <div className={`p-4 ${darkMode ? 'border-white/5' : 'border-gray-200'} border-t space-y-3`}>
                {/* Model Health Stats */}
                <div className={`${darkMode ? 'bg-emerald-500/5' : 'bg-green-50'} border border-emerald-500/10 rounded-xl p-3`}>
                    <div className="flex justify-between items-center mb-1">
                        <span className={`text-[10px] font-bold ${darkMode ? 'text-gray-500' : 'text-gray-600'} uppercase`}>Model Accuracy</span>
                        <span className="text-emerald-500 font-bold text-[10px]">90.0%</span>
                    </div>
                    <div className="h-1 bg-white/5 rounded-full overflow-hidden">
                        <div className="h-full bg-emerald-500" style={{ width: '90%' }}></div>
                    </div>
                </div>

                <div className={`${darkMode ? 'bg-slate-900/50' : 'bg-gray-100'} rounded-xl p-4 transition-colors duration-300`}>
                    <p className={`text-xs ${darkMode ? 'text-gray-500' : 'text-gray-600'} mb-2`}>Market Status</p>
                    <div className="flex items-center gap-2">
                        <span className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></span>
                        <span className="text-xs text-green-400 font-medium">Open</span>
                    </div>
                </div>
            </div>
        </div>
    );
}
