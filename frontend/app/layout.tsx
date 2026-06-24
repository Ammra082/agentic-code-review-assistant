import type { Metadata } from 'next';
import './globals.css';
import { Providers } from '@/components/Providers';
import Navbar from '@/components/Navbar';

export const metadata: Metadata = {
  title: 'Agentic Code Review Assistant',
  description: 'AI-powered automated code review — docstring generation, bug detection, and GitHub PR creation.',
  keywords: ['code review', 'AI', 'docstrings', 'bug detection', 'GitHub', 'LangGraph'],
  authors: [{ name: 'Agentic Code Review' }],
  openGraph: {
    title: 'Agentic Code Review Assistant',
    description: 'Automated AI code reviews with real PRs on GitHub',
    type: 'website',
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap"
          rel="stylesheet"
        />
        <meta name="theme-color" content="#0a0a0f" />
      </head>
      <body className="min-h-screen bg-void text-text antialiased">
        <Providers>
          <Navbar />
          <main className="pt-24 pb-16 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
            {children}
          </main>
        </Providers>
      </body>
    </html>
  );
}
