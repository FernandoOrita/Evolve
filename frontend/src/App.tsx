import { Route, Routes, useLocation } from 'react-router'
import Layout from './components/Layout.tsx'
import ErrorPage from './pages/ErrorPage.tsx'
import HomePage from './pages/HomePage.tsx'

export default function App() {
  const location = useLocation()
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<HomePage />} />
        {/* /400, /404, /409, /422, /500… et toute adresse inconnue.
            key = l'URL : passer de /404 à /409 remonte la page (compte à rebours remis à zéro). */}
        <Route path="*" element={<ErrorPage key={location.key} />} />
      </Route>
    </Routes>
  )
}
