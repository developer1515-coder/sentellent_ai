import { ReactNode, useEffect } from "react";
import { Link, useLocation } from "wouter";
import { MessageSquare, Mail, Calendar, Brain, Settings } from "lucide-react";
import { ProfileMenu } from "./profile-menu";
import { useAuth, SESSION_EXPIRED_EVENT } from "@/lib/auth";
import { useListEmails, setOn401Handler } from "@/lib/api-client";
import { useSessionExpiry } from "@/hooks/use-session-expiry";

const navItems = [
  { href: "/dashboard", label: "Chat", icon: MessageSquare },
  { href: "/email", label: "Email", icon: Mail },
  { href: "/calendar", label: "Calendar", icon: Calendar },
  { href: "/memory", label: "Memory", icon: Brain },
  { href: "/settings", label: "Settings", icon: Settings },
];

const PAGE_TITLES: Record<string, string> = {
  "/dashboard": "Chat",
  "/email": "Email",
  "/calendar": "Calendar",
  "/memory": "Memory Inspector",
  "/settings": "Settings",
};

function UnreadBadge({ count }: { count: number }) {
  if (count <= 0) return null;
  return (
    <span className="ml-auto flex h-4 min-w-4 items-center justify-center rounded-full bg-primary px-1 text-[10px] font-semibold leading-none text-primary-foreground">
      {count > 99 ? "99+" : count}
    </span>
  );
}

function EmailUnreadCount() {
  const { isAuthenticated } = useAuth();
  const { data } = useListEmails(
    { limit: 50 },
    { query: { enabled: isAuthenticated, staleTime: 60_000 } }
  );
  const unread = data?.emails?.filter((e) => !e.isRead).length ?? 0;
  return <UnreadBadge count={unread} />;
}

export function AppLayout({ children }: { children: ReactNode }) {
  const [location] = useLocation();

  // Register the global 401 handler once — any API call that gets a 401
  // fires the session:expired event, which useSessionExpiry catches.
  useEffect(() => {
    setOn401Handler(() => {
      window.dispatchEvent(new CustomEvent(SESSION_EXPIRED_EVENT));
    });
    return () => setOn401Handler(null);
  }, []);

  // Show a "session expired" toast and redirect to login when tokens are gone.
  useSessionExpiry();

  const pageTitle =
    Object.entries(PAGE_TITLES).find(([path]) =>
      location === path || location.startsWith(path + "/")
    )?.[1] ?? "Chief of Staff";

  return (
    <div className="flex h-screen w-full overflow-hidden bg-background">
      {/* Sidebar */}
      <div className="w-56 border-r border-border bg-card flex flex-col flex-shrink-0">
        <div className="h-14 flex items-center px-5 border-b border-border gap-2">
          <div className="w-6 h-6 rounded-md bg-primary/10 flex items-center justify-center flex-shrink-0">
            <span className="text-xs font-bold text-primary">C</span>
          </div>
          <span className="font-semibold text-foreground tracking-tight text-sm">Chief of Staff</span>
        </div>

        <nav className="flex-1 p-3 space-y-0.5 overflow-y-auto">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive =
              location === item.href || location.startsWith(item.href + "/");
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-2.5 px-3 py-2 rounded-md text-sm transition-colors ${
                  isActive
                    ? "bg-primary/10 text-primary font-medium"
                    : "text-muted-foreground hover:bg-accent hover:text-foreground"
                }`}
                data-testid={`link-nav-${item.label.toLowerCase()}`}
              >
                <Icon className="h-4 w-4 flex-shrink-0" />
                <span>{item.label}</span>
                {item.label === "Email" && <EmailUnreadCount />}
              </Link>
            );
          })}
        </nav>
      </div>

      {/* Main content column */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {/* Top header bar */}
        <header className="h-14 flex items-center justify-between px-6 border-b border-border bg-card flex-shrink-0">
          <h1 className="text-sm font-semibold text-foreground">{pageTitle}</h1>
          <ProfileMenu />
        </header>

        {/* Page content */}
        <div className="flex-1 flex flex-col min-h-0 overflow-hidden bg-background">
          {children}
        </div>
      </div>
    </div>
  );
}
