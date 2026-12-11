import { useState } from 'react'
import { Link } from 'react-router'
import ApiCallBar from '../components/ApiCallBar.tsx'
import ShiftPicker from '../components/ShiftPicker.tsx'
import TestCard from '../components/TestCard.tsx'
import { SHIFT_CASES } from '../data/testCases.ts'
import styles from './HomePage.module.css'

export default function HomePage() {
  const [selectedShift, setSelectedShift] = useState(SHIFT_CASES[0]!.id)
  const [customShift, setCustomShift] = useState('')

  return (
    <>
      <section className={styles.hero}>
        <span className={styles.eyebrow}>✦ Scénarios de test</span>
        <h1>
          Qui peut couvrir <span className={styles.gradientText}>ce quart&nbsp;?</span>
        </h1>
        <p>
          Interroge l'endpoint <code>GET /api/shifts/&#123;id&#125;/available-agents</code>. Une réponse 200 ouvre la
          réponse JSON ; un quart inconnu (404) mène à la page d'erreur.
        </p>
      </section>

      <div className={styles.list}>
        <TestCard
          index={1}
          title="Agents disponibles par quart"
          description="Les quarts shf_1 et shf_2 existent et doivent retourner Marc ; les autres n'existent pas."
          tag="200 / 404"
          accent="#8b5cf6"
        >
          <ShiftPicker cases={SHIFT_CASES} selected={selectedShift} onSelect={setSelectedShift} />
          <ApiCallBar shiftId={selectedShift} />
        </TestCard>

        <TestCard
          index={2}
          title="Saisie libre"
          description="Tape n'importe quel identifiant de quart pour voir comment l'API réagit."
          tag="Exploration"
          accent="#22d3ee"
        >
          <label className={styles.inputWrap}>
            <span className={styles.inputLabel}>Identifiant du quart</span>
            <input
              className={styles.input}
              value={customShift}
              onChange={(e) => setCustomShift(e.target.value)}
              placeholder="ex. shf_2"
              spellCheck={false}
              autoComplete="off"
            />
          </label>
          <ApiCallBar shiftId={customShift} />
        </TestCard>

        <TestCard
          index={3}
          title="Route inexistante"
          description="Une adresse inconnue du frontend affiche la page 404, qui ramène à l'accueil."
          tag="Navigation"
          accent="#f472b6"
        >
          <div className={styles.linkRow}>
            <Link to="/cette-page-n-existe-pas" className="btn btn-ghost">
              Visiter /cette-page-n-existe-pas →
            </Link>
          </div>
        </TestCard>
      </div>
    </>
  )
}
