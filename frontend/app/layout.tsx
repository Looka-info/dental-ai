import './style.css'
import './studio.css'
import {GeistSans} from 'geist/font/sans'
export const metadata={title:'DentalGuard AI · X-ray studio',description:'Local panoramic dental imaging research workspace'}
export default function Layout({children}:{children:React.ReactNode}){return <html lang="en"><body className={GeistSans.className}>{children}</body></html>}
