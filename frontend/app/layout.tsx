import "./globals.css";
import { Navbar } from "@/components/Navbar";
export const metadata = {
  title: "SkinFit AI · Daily care",
  description: "Explore skin, posture and daily routines.",
};
export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>
        <Navbar />
        <main>{children}</main>
        <footer>
          SkinFit AI &nbsp; / &nbsp; Educational tools only. Consult a
          professional for medical concerns.
        </footer>
      </body>
    </html>
  );
}
