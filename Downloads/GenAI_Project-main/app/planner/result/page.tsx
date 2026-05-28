import { Suspense } from "react";
import { ResultMount } from "@/features/planner/ResultMount";

export default function ResultPage() {
  return (
    <Suspense fallback={null}>
      <ResultMount />
    </Suspense>
  );
}
