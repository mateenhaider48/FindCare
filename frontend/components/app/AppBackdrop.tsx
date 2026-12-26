/**
 * The soft blue backdrop the glass surfaces sit on: a few blurred light
 * shapes in the product palette and a faint dot grid. Fixed behind the page.
 */
export default function AppBackdrop() {
  return (
    <div aria-hidden className="pointer-events-none fixed inset-0 -z-10 overflow-hidden bg-page print:hidden">
      <div
        data-motion
        className="absolute -top-[18%] -left-[12%] size-[46rem] rounded-full bg-sky-soft/80 blur-3xl"
        style={{ animation: "fcDrift 26s ease-in-out infinite" }}
      />
      <div
        data-motion
        className="absolute top-[8%] -right-[14%] size-[40rem] rounded-full bg-primary-soft blur-3xl"
        style={{ animation: "fcDrift 32s ease-in-out -8s infinite reverse" }}
      />
      <div
        data-motion
        className="absolute -bottom-[22%] left-[28%] size-[42rem] rounded-full bg-[radial-gradient(circle,rgb(169_208_245/0.7),rgb(240_154_146/0.18)_60%,transparent_70%)] blur-3xl"
        style={{ animation: "fcDrift 38s ease-in-out -16s infinite" }}
      />
      <div className="absolute inset-0 bg-[radial-gradient(rgb(15_37_64/0.07)_1px,transparent_1px)] [mask-image:radial-gradient(ellipse_at_center,black_30%,transparent_75%)] bg-[size:22px_22px]" />
    </div>
  );
}
