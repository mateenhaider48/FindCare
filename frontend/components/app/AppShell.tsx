"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { ChartNoAxesColumn, History, LayoutDashboard, LogOut, Phone, Settings, Stethoscope, Users } from "lucide-react";
import AppBackdrop from "@/components/app/AppBackdrop";
import Logo from "@/components/brand/Logo";
import { signOut } from "@/lib/auth-client";
import { site } from "@/lib/site";
import { cn } from "@/lib/utils";

const items = [
  { label: "Dashboard", short: "Home", href: site.routes.dashboard, icon: LayoutDashboard },
  { label: "Consultation", short: "Consult", href: site.routes.consultation, icon: Stethoscope },
  { label: "AI doctors", short: "Doctors", href: site.routes.doctors, icon: Users },
  { label: "History", short: "History", href: site.routes.history, icon: History },
  { label: "Insights", short: "Insights", href: site.routes.insights, icon: ChartNoAxesColumn },
  { label: "Settings", short: "Settings", href: site.routes.settings, icon: Settings },
];

export const initials = (name: string) =>
  name
    .split(/\s+/)
    .map((w) => w[0]?.toUpperCase())
    .filter(Boolean)
    .slice(0, 2)
    .join("");

export default function AppShell({
  user,
  children,
}: {
  user: { name: string; email?: string };
  children: React.ReactNode;
}) {
  const path = usePathname();
  const router = useRouter();
  const logout = async () => {
    await signOut();
    router.replace(site.routes.login);
    router.refresh();
  };
  const active = (href: string) => path === href || path.startsWith(href + "/");

  return (
    <div className="relative isolate flex min-h-screen">
      <AppBackdrop />

      {/* Desktop: a floating glass sidebar */}
      <aside className="sticky top-0 hidden h-screen w-[17rem] shrink-0 p-3 print:hidden lg:block">
        <div className="glass-strong flex h-full flex-col rounded-[1.75rem] p-4">
          <div className="px-2 pt-1">
            <Logo />
          </div>

          <nav className="mt-7 flex flex-1 flex-col gap-1" aria-label="Main">
            <p className="px-3 pb-1 text-[11px] font-semibold tracking-wider text-muted uppercase">Menu</p>
            {items.map(({ label, href, icon: Icon }) => {
              const on = active(href);
              return (
                <Link
                  key={href}
                  href={href}
                  aria-current={on ? "page" : undefined}
                  className={cn(
                    "group relative flex items-center gap-3 rounded-2xl px-3 py-2.5 text-sm font-medium transition-all",
                    on
                      ? "bg-white text-primary shadow-[0_8px_20px_-12px_rgb(62_142_222/0.7)] ring-1 ring-white"
                      : "text-slate hover:bg-white/60 hover:text-ink",
                  )}
                >
                  <span
                    className={cn(
                      "flex size-8 items-center justify-center rounded-xl transition-colors",
                      on ? "bg-primary text-white" : "bg-white/70 text-slate group-hover:text-primary",
                    )}
                  >
                    <Icon className="size-4" />
                  </span>
                  {label}
                </Link>
              );
            })}
          </nav>

          <a
            href="tel:1122"
            className="mb-3 flex items-center gap-3 rounded-2xl border border-danger/15 bg-danger-soft/70 p-3 text-xs leading-snug text-danger transition-colors hover:bg-danger-soft"
          >
            <span className="flex size-8 shrink-0 items-center justify-center rounded-xl bg-white/80">
              <Phone className="size-4" />
            </span>
            <span>
              <span className="block font-semibold">Emergency? Call 1122</span>
              FindCare gives guidance only.
            </span>
          </a>

          <div className="glass-soft flex items-center gap-3 rounded-2xl p-2.5">
            <span className="flex size-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-primary to-sky-ink text-xs font-bold text-white">
              {initials(user.name) || "P"}
            </span>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-semibold text-ink capitalize">{user.name}</p>
              {user.email && <p className="truncate text-[11px] text-muted">{user.email}</p>}
            </div>
            <button
              type="button"
              onClick={logout}
              aria-label="Log out"
              title="Log out"
              className="rounded-xl p-2 text-slate transition-colors hover:bg-danger-soft hover:text-danger"
            >
              <LogOut className="size-4" />
            </button>
          </div>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col pb-24 lg:pb-0">
        {/* Mobile: glass top bar */}
        <header className="glass-strong sticky top-0 z-20 flex items-center justify-between rounded-none border-x-0 border-t-0 px-4 py-3 print:hidden lg:hidden">
          <Logo />
          <div className="flex items-center gap-2">
            <span className="flex size-8 items-center justify-center rounded-xl bg-gradient-to-br from-primary to-sky-ink text-[11px] font-bold text-white">
              {initials(user.name) || "P"}
            </span>
            <button type="button" onClick={logout} aria-label="Log out" className="rounded-full p-2 text-slate hover:bg-white/70">
              <LogOut className="size-5" />
            </button>
          </div>
        </header>
        {children}
      </div>

      {/* Mobile: floating glass tab bar */}
      <nav
        aria-label="Main"
        className="glass-strong fixed inset-x-3 bottom-3 z-20 grid grid-cols-5 rounded-3xl p-1.5 print:hidden lg:hidden"
      >
        {items
          .filter((i) => i.href !== site.routes.settings)
          .map(({ short, href, icon: Icon }) => {
            const on = active(href);
            return (
              <Link
                key={href}
                href={href}
                aria-current={on ? "page" : undefined}
                className={cn(
                  "flex flex-col items-center gap-1 rounded-2xl py-2 text-[10.5px] font-medium transition-colors",
                  on ? "bg-white text-primary shadow-sm" : "text-muted",
                )}
              >
                <Icon className="size-5" />
                {short}
              </Link>
            );
          })}
      </nav>
    </div>
  );
}
