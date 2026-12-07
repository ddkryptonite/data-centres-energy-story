import type { Metadata } from 'next';
import './globals.css';
export const metadata: Metadata = {title:'The energy behind AI | Data Engines',description:'Explore data-centre demand, regional growth and efficiency through IEA data analysed in Supabase.'};
export default function RootLayout({children}:Readonly<{children:React.ReactNode}>){return <html lang="en"><body>{children}</body></html>}
