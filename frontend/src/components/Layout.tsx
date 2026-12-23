import { Outlet, NavLink } from 'react-router-dom'
import { ShieldCheck, BookOpen, Upload, House, GitCompareArrows } from 'lucide-react'

export default function Layout() {
  const navCls = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium transition-all duration-200 ${
      isActive
        ? 'bg-[#142342] text-white shadow-[0_5px_16px_rgba(20,35,66,0.16)]'
        : 'text-fp-muted hover:bg-white hover:text-fp-accent'
    }`

  return (
    <div className="flex min-h-screen flex-col">
      <header className="sticky top-0 z-50 border-b border-fp-border/80 bg-[#F8F5EC]/90 backdrop-blur-xl">
        <nav className="mx-auto flex h-[76px] max-w-7xl items-center justify-between gap-4 px-4">
          <NavLink to="/" className="group flex shrink-0 items-center gap-3" aria-label="FP.ai home">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#142342] text-white shadow-[0_8px_20px_rgba(20,35,66,0.2)] transition-transform group-hover:-rotate-3">
              <ShieldCheck className="h-5 w-5" strokeWidth={1.8} />
            </div>
            <span className="text-[19px] font-semibold tracking-[-0.055em] text-[#111827]">
              FP<span className="text-[#142342]">.Ai</span>
            </span>
          </NavLink>

          <div className="flex items-center gap-1 overflow-x-auto">
            <NavLink to="/" className={navCls} end>
              <House className="h-4 w-4" /><span className="hidden sm:inline">Overview</span>
            </NavLink>
            <NavLink to="/analysis" className={navCls}>
              <Upload className="h-4 w-4" /><span className="hidden sm:inline">Review</span>
            </NavLink>
            <NavLink to="/packet-review" className={navCls}>
              <GitCompareArrows className="h-4 w-4" /><span className="hidden sm:inline">Packet review</span>
            </NavLink>
            <NavLink to="/knowledge" className={navCls}>
              <BookOpen className="h-4 w-4" /><span className="hidden sm:inline">Reference library</span>
            </NavLink>
          </div>

          <div className="hidden items-center gap-2 text-xs text-fp-muted lg:flex">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-600" />
            Contract intelligence workspace
          </div>
        </nav>
      </header>

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-8 sm:py-10">
        <Outlet />
      </main>

      <footer className="border-t border-fp-border bg-[#F3EFE5] px-4 py-6 text-center text-xs text-fp-muted">
        <span className="font-semibold tracking-tight text-[#142342]">FP.Ai</span>
        <span className="mx-2">·</span>
        Evidence-led contract review support
        <span className="mx-2">·</span>
        Not legal advice
      </footer>
    </div>
  )
}
