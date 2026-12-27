import { Stethoscope } from "lucide-react";
import DoctorAvatar from "@/components/brand/DoctorAvatar";
import type { DoctorInfo } from "@/lib/doctors";
import { cn } from "@/lib/utils";

/** Round headshot of an AI doctor, or a stethoscope for agents without one. */
export default function DoctorBadge({ doctor, className }: { doctor: DoctorInfo; className?: string }) {
  return (
    <span
      className={cn(
        "flex size-10 shrink-0 items-center justify-center overflow-hidden rounded-2xl bg-gradient-to-b from-mist to-primary-soft ring-1 ring-white",
        className,
      )}
    >
      {doctor.avatar ? (
        <DoctorAvatar {...doctor.avatar} framing="headshot" state="idle" animated={false} label="" />
      ) : (
        <Stethoscope className="size-4 text-primary" aria-hidden />
      )}
    </span>
  );
}
