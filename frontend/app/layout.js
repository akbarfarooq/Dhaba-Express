export const metadata = { title: "Dhaba Express Online" };

export default function Layout({ children }) {
  return (
    <html lang="en">
      <head><link rel="stylesheet" href="/styles.css" /></head>
      <body>{children}</body>
    </html>
  );
}
