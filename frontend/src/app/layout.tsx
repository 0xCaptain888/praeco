import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'Praeco — Citation Economy',
  description: 'AI search that pays creators. Every citation, every time.',
  openGraph: {
    title: 'Praeco — Citation Economy',
    description: 'The herald was paid for every retelling, not only the first.',
    type: 'website',
  },
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-[#0a0a0f] text-[#e8e6e0]">
        {children}
      </body>
    </html>
  )
}
