import "./globals.css";
export const metadata = { title: "Job Intelligence | USA Remote IT", description: "Remote IT job intelligence and lead management" };
export default function RootLayout({children}:{children:React.ReactNode}) {
  return <html lang="en"><body>{children}</body></html>;
}
