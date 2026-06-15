export const metadata = {
  title: "DocQuery — RAG Document Q&A",
  description: "Upload PDFs and ask grounded questions with citations.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
