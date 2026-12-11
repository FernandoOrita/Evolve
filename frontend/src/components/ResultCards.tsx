import type { AvailableAgent, Assignment } from '../api/shiftsApi.ts'
import { agentName, shiftTitle } from '../data/testCases.ts'
import { useStorage } from '../hooks/storageContext.ts'
import { initials } from '../utils/initials.ts'
import styles from './ResultCards.module.css'

/** Résumé de GET available-agents : une carte par agent, ou un message si la liste est vide. */
export function AgentCards({ agents }: { agents: AvailableAgent[] }) {
  if (agents.length === 0) {
    return (
      <p className={styles.empty}>La réponse est un tableau vide : personne n'est qualifié et libre pour ce quart.</p>
    )
  }
  return (
    <ul className={styles.agents}>
      {agents.map((agent, i) => (
        <li key={agent.id} className={styles.agent} style={{ animationDelay: `${150 + i * 90}ms` }}>
          <span className={styles.avatar}>{initials(agent.name)}</span>
          <span>
            <span className={styles.name}>{agent.name}</span>
            <span className={styles.sub}>{agent.id}</span>
          </span>
        </li>
      ))}
    </ul>
  )
}

/** Résumé de POST assignments : l'agent relié au quart. */
export function AssignmentCard({ assignment }: { assignment: Assignment }) {
  const name = agentName(assignment.agentId)
  const storage = useStorage()
  const where = storage.state === 'ready' ? storage.info.label : 'le stockage'
  return (
    <div className={styles.assignment}>
      <span className={styles.assignmentId}>{assignment.id}</span>
      <div className={styles.link}>
        <div className={styles.agent} style={{ animationDelay: '150ms' }}>
          <span className={styles.avatar}>{initials(name)}</span>
          <span>
            <span className={styles.name}>{name}</span>
            <span className={styles.sub}>{assignment.agentId}</span>
          </span>
        </div>
        <span className={styles.arrow} aria-hidden="true">
          →
        </span>
        <div className={`${styles.agent} ${styles.shift}`} style={{ animationDelay: '300ms' }}>
          <span className={`${styles.avatar} ${styles.shiftIcon}`}>🗓️</span>
          <span>
            <span className={styles.name}>{shiftTitle(assignment.shiftId)}</span>
            <span className={styles.sub}>{assignment.shiftId}</span>
          </span>
        </div>
      </div>
      <p className={styles.saved}>💾 Enregistrée dans <strong>{where}</strong> : relance le test 1 pour voir l'effet sur les disponibilités.</p>
    </div>
  )
}
