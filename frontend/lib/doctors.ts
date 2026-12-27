import type { DoctorAvatarProps } from "@/components/brand/DoctorAvatar";
import { DOCTORS } from "@/components/landing/data";
import { JUNIOR_DOCTOR } from "@/lib/consultations";

/** "Allergy & Immunology" -> "allergy_immunology", the agents' specialty name. */
export const specialtyOf = (field: string) => field.toLowerCase().replace(/\s*&\s*|\s+/g, "_");

const titleCase = (specialty: string) =>
  specialty
    .split("_")
    .map((w) => (w === "ent" ? "ENT" : w.charAt(0).toUpperCase() + w.slice(1)))
    .join(" ");

export type DoctorInfo = { name: string; field: string; avatar?: DoctorAvatarProps };

/**
 * The doctor shown for a specialty the agents answered as. The 22 listed
 * specialists have a name and avatar; the general agent is the junior doctor;
 * the other agents are shown by their field.
 */
export function doctorFor(specialty: string | null | undefined): DoctorInfo {
  if (!specialty || specialty === "general") {
    return { name: JUNIOR_DOCTOR.name, field: "General Physician", avatar: JUNIOR_DOCTOR.avatar };
  }
  const listed = DOCTORS.find((d) => specialtyOf(d.field) === specialty);
  if (listed) return { name: listed.name, field: listed.field, avatar: listed.avatar };
  if (specialty === "dentist") return { name: "Dental AI doctor", field: "Dentistry" };
  return { name: `${titleCase(specialty)} AI doctor`, field: titleCase(specialty) };
}
