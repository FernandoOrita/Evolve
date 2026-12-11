import { Link } from 'react-router'
import TestCard from '../components/TestCard.tsx'
import AvailableAgentsTest from '../features/AvailableAgentsTest.tsx'
import BookingTest from '../features/BookingTest.tsx'
import ConcurrentBookingTest from '../features/ConcurrentBookingTest.tsx'
import styles from './HomePage.module.css'

export default function HomePage() {
  return (
    <>
      <section className={styles.hero}>
        <span className={styles.eyebrow}>✦ Scénarios de test</span>
        <h1>
          Qui peut couvrir <span className={styles.gradientText}>ce quart&nbsp;?</span>
        </h1>
        <p>
          Un succès ouvre la réponse JSON ; une erreur (400, 404, 409, 422…) mène à la page de ce code, qui ramène
          ici.
        </p>
      </section>

      <div className={styles.list}>
        <TestCard
          index={1}
          title="Agents disponibles par quart"
          description={<>GET <code>/api/shifts/&#123;id&#125;/available-agents</code> · shf_1 et shf_2 doivent retourner Marc ; les autres n'existent pas.</>}
          tag="200 / 404"
          accent="#8b5cf6"
        >
          <AvailableAgentsTest />
        </TestCard>

        <TestCard
          index={2}
          title="Réserver un agent"
          description={<>POST <code>/api/shifts/&#123;id&#125;/assignments</code> · Marc sur shf_2 réussit une fois ; la deuxième fois, le quart est complet (409).</>}
          tag="201 / 404 / 409 / 422"
          accent="#fbbf24"
        >
          <BookingTest />
        </TestCard>

        <TestCard
          index={3}
          title="Réservations simultanées"
          description={<>Deux POST <code>/api/shifts/&#123;id&#125;/assignments</code> partent au même instant. Sur la dernière place, une seule peut réussir : l'autre reçoit 409.</>}
          tag="Atomicité"
          accent="#34d399"
        >
          <ConcurrentBookingTest />
        </TestCard>

        <TestCard
          index={4}
          title="Saisie libre"
          description="Tape n'importe quel identifiant de quart pour voir comment l'API réagit."
          tag="Exploration"
          accent="#22d3ee"
        >
          <AvailableAgentsTest freeInput />
        </TestCard>

        <TestCard
          index={5}
          title="Pages d'erreur"
          description="Chaque code a sa page, avec retour automatique à l'accueil. Une adresse inconnue donne la page 404."
          tag="Navigation"
          accent="#f472b6"
        >
          <div className={styles.linkRow}>
            {[400, 404, 405, 409, 422, 500, 503].map((code) => (
              <Link key={code} to={`/${code}`} className="btn btn-ghost">
                {code}
              </Link>
            ))}
            <Link to="/cette-page-n-existe-pas" className="btn btn-ghost">
              /cette-page-n-existe-pas →
            </Link>
          </div>
        </TestCard>
      </div>
    </>
  )
}
