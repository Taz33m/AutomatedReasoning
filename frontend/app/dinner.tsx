import { useState } from 'react'

// Keep the guest labels in the order of the five-person example's cycle.
const ring = [
  { guest: 0, x: 116, y: 26 },
  { guest: 3, x: 205, y: 91 },
  { guest: 2, x: 171, y: 196 },
  { guest: 1, x: 61, y: 196 },
  { guest: 4, x: 27, y: 91 },
]
const sixth = { guest: 5, x: 116, y: 120 }

function position({ x, y }: typeof sixth) {
  return { left: `${(100 * x) / 232}%`, top: `${(100 * y) / 222}%` }
}

export default function Dinner() {
  const [friends, setFriends] = useState([0, 3, 1])
  const friendly = friends.length >= 3
  // At least three spokes match. In a five-cycle, any three vertices
  // contain both an adjacent and a nonadjacent pair.
  const pairs = ring.map((a, i) => [a, ring[(i + (friendly ? 1 : 2)) % ring.length]])
  const [a, b] = pairs.find((pair) => pair.every((p) => friends.includes(p.guest) === friendly))!
  const trio = [a, b, sixth]

  function toggle(guest: number) {
    setFriends((previous) =>
      previous.includes(guest) ? previous.filter((n) => n !== guest) : [...previous, guest],
    )
  }

  return (
    <section className="dinner" aria-label="Dinner illustration">
      <p>
        Pick any guest. Among the other five, they have at least three friends or at least three
        strangers. In the first case, two friends who know each other form a trio with the guest.
        If no pair knows each other, the three are mutual strangers. The other case works in reverse.
      </p>
      <div className={friendly ? 'party friends' : 'party strangers'}>
        <div
          className="ring"
          role="group"
          aria-label="Guest 5’s friendships"
          aria-description="Only neighbors in the cycle 0, 3, 2, 1, 4, 0 are friends among the outer guests."
        >
          <svg viewBox="0 0 232 222" aria-hidden="true">
            <polygon points={ring.map((p) => `${p.x},${p.y}`).join(' ')} />
            {ring.map(({ guest, x, y }) => (
              <line
                key={guest}
                x1={x}
                y1={y}
                x2={sixth.x}
                y2={sixth.y}
                strokeDasharray={friends.includes(guest) ? undefined : '5 5'}
              />
            ))}
            <polygon
              className="trio"
              points={trio.map((p) => `${p.x},${p.y}`).join(' ')}
              strokeDasharray={friendly ? undefined : '5 5'}
            />
          </svg>
          {ring.map((seat) => (
            <button
              key={seat.guest}
              style={position(seat)}
              aria-label={`Friendship between ${seat.guest} and 5`}
              aria-pressed={friends.includes(seat.guest)}
              className={trio.includes(seat) ? 'highlight' : undefined}
              onClick={() => toggle(seat.guest)}
            >
              {seat.guest}
            </button>
          ))}
          <span style={position(sixth)} className="highlight">
            5
          </span>
        </div>
        <div className="party-guide">
          <h3>Illustration · Guest 5 joins</h3>
          <p>
            The outer five keep their friendships in a ring. Select a guest to change their link to
            5 in this illustration only.
          </p>
          <div className="key">
            <span>Friends</span>
            <span>Strangers</span>
          </div>
          <output aria-live="polite">
            Mutual {friendly ? 'friends' : 'strangers'} · {a.guest}, {b.guest} and 5
          </output>
        </div>
      </div>
    </section>
  )
}
