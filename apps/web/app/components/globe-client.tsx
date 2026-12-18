"use client";

import dynamic from "next/dynamic";

const DistrictGlobe = dynamic(
  () => import("./district-globe").then((mod) => mod.DistrictGlobe),
  {
    ssr: false,
    loading: () => (
      <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#05070a] text-sm text-slate-400">
        Loading India’s 787 districts…
      </div>
    ),
  },
);

export function GlobeClient() {
  return <DistrictGlobe />;
}