import Script from "next/script";
import shell from "./shell.json";

export default function Home() {
  return (
    <>
      <div data-api={process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"} dangerouslySetInnerHTML={{ __html: shell }} />
      <Script src="/app.js" type="module" strategy="afterInteractive" />
    </>
  );
}
