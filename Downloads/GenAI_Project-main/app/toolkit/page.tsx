import { ToolkitMount } from "@/features/toolkit/ToolkitMount";
import { sampleToolkitArticles } from "@/lib/mock-data";

export default function ToolkitPage() {
  return <ToolkitMount articles={sampleToolkitArticles} />;
}
