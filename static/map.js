// SF Pulse neighborhood map page — minimal placeholder.
// Renders a simple list of items grouped by neighborhood, fetched from /api.

(async function () {
  const mount = document.getElementById('mapMount')
  if (!mount) return
  try {
    const [restaurants, events] = await Promise.all([
      fetch('/api/restaurants').then((r) => r.json()),
      fetch('/api/events').then((r) => r.json()),
    ])
    const groups = {}
    for (const r of restaurants) {
      const key = r.neighborhood || 'Other SF'
      ;(groups[key] = groups[key] || { restaurants: [], events: [] }).restaurants.push(r)
    }
    for (const e of events) {
      const key = deriveNeighborhood(e.location)
      ;(groups[key] = groups[key] || { restaurants: [], events: [] }).events.push(e)
    }
    const sections = Object.entries(groups)
      .sort(([a], [b]) => a.localeCompare(b))
      .map(
        ([name, g]) => `
        <section class="mapGroup">
          <h2>${escape(name)}</h2>
          <p>${g.restaurants.length} restaurants · ${g.events.length} events</p>
        </section>
      `
      )
      .join('')
    mount.innerHTML = sections || '<p>No data yet.</p>'
  } catch (err) {
    mount.innerHTML = '<p>Failed to load map data.</p>'
    console.error(err)
  }

  function deriveNeighborhood(location) {
    if (!location) return 'Other SF'
    const lower = location.toLowerCase()
    if (/\bmission\b|dolores park|mission st/.test(lower)) return 'Mission'
    if (/\bsoma\b|south of market/.test(lower)) return 'SoMa'
    if (/potrero hill|vermont & 20th/.test(lower)) return 'Potrero Hill'
    if (/golden gate park|hippie hill/.test(lower)) return 'Golden Gate Park'
    if (/financial district|main to great highway/.test(lower)) return 'Financial District'
    if (/civic center|main public library/.test(lower)) return 'Civic Center'
    if (/marina|fort mason/.test(lower)) return 'Marina'
    if (/yerba buena/.test(lower)) return 'Yerba Buena'
    if (/\bhaight\b/.test(lower)) return 'Haight'
    if (/sunset/.test(lower)) return 'Sunset'
    if (/richmond/.test(lower)) return 'Richmond'
    if (/castro/.test(lower)) return 'Castro'
    return 'Other SF'
  }

  function escape(value) {
    return String(value)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;')
  }
})()
