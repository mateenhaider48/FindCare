import AppShell from "@/components/app/AppShell";
import { requireUser } from "@/lib/session";

// Every app page needs a verified session, not just the cookie the proxy saw.
export default async function AppLayout({ children }: { children: React.ReactNode }) {
  const user = await requireUser();
  return <AppShell user={{ name: user.name, email: user.email }}>{children}</AppShell>;
}
