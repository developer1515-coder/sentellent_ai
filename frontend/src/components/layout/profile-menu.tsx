import { useState } from "react";
import { useGetProfile, useUpdateProfile } from "@/lib/api-client";
import { useAuth } from "@/lib/auth";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useToast } from "@/hooks/use-toast";
import { LogOut, Pencil, Check, X } from "lucide-react";

export function ProfileMenu() {
  const { logout } = useAuth();
  const { data: profile, refetch } = useGetProfile();
  const updateMutation = useUpdateProfile();
  const { toast } = useToast();
  const [editing, setEditing] = useState(false);
  const [open, setOpen] = useState(false);

  const [draftName, setDraftName] = useState("");
  const [draftStyle, setDraftStyle] = useState<string>("");

  const initials = profile?.display_name
    ? profile.display_name
        .split(" ")
        .map((n: string) => n[0])
        .slice(0, 2)
        .join("")
        .toUpperCase()
    : "?";

  function startEdit() {
    setDraftName(profile?.display_name ?? "");
    setDraftStyle(profile?.communication_style ?? "formal");
    setEditing(true);
  }

  function cancelEdit() {
    setEditing(false);
  }

  function saveEdit() {
    if (!profile) return;
    updateMutation.mutate(
      {
        data: {
          name: draftName,
          communicationStyle: draftStyle as "formal" | "casual" | "concise" | "detailed",
          workHoursStart: profile.work_hours_start,
          workHoursEnd: profile.work_hours_end,
          timezone: profile.timezone,
          avoidMornings: profile.avoid_meeting_times?.some((t: any) => t.start === "00:00" && t.end === "12:00") ?? false,
          avoidEvenings: profile.avoid_meeting_times?.some((t: any) => t.start === "17:00" && t.end === "23:59") ?? false,
        },
      },
      {
        onSuccess: () => {
          refetch();
          setEditing(false);
          toast({ title: "Profile updated" });
        },
        onError: () => {
          toast({ title: "Failed to save", variant: "destructive" });
        },
      }
    );
  }

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <button
          className="flex items-center justify-center w-8 h-8 rounded-full ring-2 ring-border hover:ring-primary/50 transition-all focus:outline-none"
          data-testid="btn-profile-menu"
          aria-label="Profile menu"
        >
          {profile?.picture ? (
            <img
              src={profile.picture}
              alt={profile.display_name || "Profile"}
              className="w-8 h-8 rounded-full object-cover"
            />
          ) : (
            <div className="w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center">
              <span className="text-xs font-semibold text-primary">{initials}</span>
            </div>
          )}
        </button>
      </PopoverTrigger>

      <PopoverContent
        align="end"
        sideOffset={10}
        className="w-72 p-0 shadow-xl border border-border bg-card"
        data-testid="popover-profile"
      >
        {/* Header — avatar + identity */}
        <div className="flex items-center gap-3 p-4">
          {profile?.picture ? (
            <img
              src={profile.picture}
              alt={profile.display_name || "Profile"}
              className="w-12 h-12 rounded-full object-cover ring-2 ring-border flex-shrink-0"
            />
          ) : (
            <div className="w-12 h-12 rounded-full bg-primary/10 border border-primary/20 flex items-center justify-center flex-shrink-0">
              <span className="text-base font-semibold text-primary">{initials}</span>
            </div>
          )}
          <div className="min-w-0">
            <p className="text-sm font-semibold text-foreground truncate" data-testid="text-profile-name">
              {profile?.display_name ?? "Loading…"}
            </p>
            <p className="text-xs text-muted-foreground truncate" data-testid="text-profile-email">
              {profile?.email ?? ""}
            </p>
          </div>
        </div>

        <Separator />

        {/* Editable section */}
        <div className="p-4 space-y-3">
          {!editing ? (
            <>
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-xs text-muted-foreground">Communication style</p>
                  <p className="text-sm capitalize text-foreground mt-0.5">
                    {profile?.communication_style ?? "—"}
                  </p>
                </div>
                <button
                  onClick={startEdit}
                  className="p-1.5 rounded-md text-muted-foreground hover:text-foreground hover:bg-accent transition-colors"
                  aria-label="Edit profile"
                  data-testid="btn-edit-profile"
                >
                  <Pencil className="h-3.5 w-3.5" />
                </button>
              </div>
            </>
          ) : (
            <div className="space-y-3">
              <div className="space-y-1.5">
                <Label className="text-xs">Display Name</Label>
                <Input
                  value={draftName}
                  onChange={(e) => setDraftName(e.target.value)}
                  className="h-8 text-sm bg-background"
                  data-testid="input-profile-name"
                  autoFocus
                />
              </div>
              <div className="space-y-1.5">
                <Label className="text-xs">Communication Style</Label>
                <Select value={draftStyle} onValueChange={setDraftStyle}>
                  <SelectTrigger className="h-8 text-sm bg-background" data-testid="select-profile-style">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="formal">Formal</SelectItem>
                    <SelectItem value="casual">Casual</SelectItem>
                    <SelectItem value="concise">Concise</SelectItem>
                    <SelectItem value="detailed">Detailed</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="flex gap-2 pt-1">
                <Button
                  size="sm"
                  className="flex-1 h-8"
                  onClick={saveEdit}
                  disabled={updateMutation.isPending}
                  data-testid="btn-save-profile"
                >
                  <Check className="h-3.5 w-3.5 mr-1" />
                  {updateMutation.isPending ? "Saving…" : "Save"}
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  className="h-8 px-3"
                  onClick={cancelEdit}
                  data-testid="btn-cancel-edit"
                >
                  <X className="h-3.5 w-3.5" />
                </Button>
              </div>
            </div>
          )}
        </div>

        <Separator />

        {/* Sign out */}
        <div className="p-2">
          <button
            onClick={() => { setOpen(false); logout(); }}
            className="flex w-full items-center gap-2 px-3 py-2 rounded-md text-sm text-muted-foreground hover:bg-accent hover:text-foreground transition-colors"
            data-testid="btn-profile-logout"
          >
            <LogOut className="h-4 w-4" />
            Sign Out
          </button>
        </div>
      </PopoverContent>
    </Popover>
  );
}
