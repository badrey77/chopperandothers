// Mission data. Everything that makes one level differ from another lives here.
//  camps   x, n = hostages held, y = optional roof/deck height
//  pads    friendly landing pads (first one is home base)
//  guards  units placed near each camp; roam = units spread along the map
//  air     what can fly in, and how often (seconds between arrivals)
const LEVELS = [
  {
    id: 'jungle', name: 'Green Hell', place: 'Jungle', seed: 11, width: 5600, quota: 10,
    brief: 'Rain, low cloud and riflemen under the canopy.',
    sky: ['#0d3436', '#3f7f68', '#d9cf86'], haze: '#a9bd84', sun: ['#fff3bd', .62, 285, 46],
    ground: ['#2d4a26', '#101f16'], turf: '#6f9a37', ink: '#0b1a14',
    camps: [{ x: 1650, n: 5 }, { x: 3250, n: 5 }, { x: 4900, n: 6 }],
    pads: [260],
    guards: { soldier: 2, tank: 0 }, roam: { soldier: 5, tank: 2, aa: 1 },
    air: { every: 17, max: 1, kinds: ['heli', 'drone'] },
    weather: 'rain', gust: 0, storm: true,
    boss: { kind: 'warhog', name: 'Warhog siege tank', hp: 210, attacks: ['shell', 'burst'], pace: 1.9 },
    root: 41
  },
  {
    id: 'desert', name: 'Scorched Mile', place: 'Desert', seed: 27, width: 6400, quota: 14,
    brief: 'Sandstorm gusts shove you around. Flak on the dunes.',
    sky: ['#b8452a', '#ee9a4d', '#fbe2a4'], haze: '#f6cd8a', sun: ['#fff7da', .3, 150, 38],
    ground: ['#d08a42', '#7c3f22'], turf: '#f4c677', ink: '#3b1a12',
    camps: [{ x: 1450, n: 4 }, { x: 2750, n: 5 }, { x: 4500, n: 5 }, { x: 5800, n: 6 }],
    pads: [260, 3620],
    guards: { soldier: 2, tank: 1 }, roam: { soldier: 4, tank: 2, aa: 3 },
    air: { every: 15, max: 2, kinds: ['heli', 'jet', 'drone'] },
    weather: 'dust', gust: 230, storm: false,
    boss: { kind: 'scarab', name: 'Scarab missile crawler', hp: 290, attacks: ['missile', 'burst', 'shell'], pace: 1.7 },
    root: 38
  },
  {
    id: 'mountain', name: 'Thin Air', place: 'Mountain', seed: 35, width: 6800, quota: 16,
    brief: 'High ridges, snow and downdrafts. Missile trucks in the valleys.',
    sky: ['#27457c', '#86abd6', '#f8d8cc'], haze: '#d6dcea', sun: ['#fff1e6', .74, 250, 30],
    ground: ['#5e6c85', '#262f45'], turf: '#f7fbff', ink: '#182036',
    camps: [{ x: 1500, n: 4, y: 400 }, { x: 2650, n: 5, y: 330 }, { x: 4350, n: 6, y: 420 }, { x: 5300, n: 4, y: 300 }, { x: 6350, n: 5, y: 390 }],
    pads: [260, 3480],
    guards: { soldier: 2, aa: 1 }, roam: { soldier: 3, sam: 3, aa: 1 },
    air: { every: 14, max: 2, kinds: ['heli', 'heli', 'jet'] },
    weather: 'snow', gust: 150, downdraft: 130, storm: false,
    boss: { kind: 'kestrel', name: 'Kestrel twin-rotor gunship', hp: 340, attacks: ['burst', 'missile', 'fan'], pace: 1.5 },
    root: 45
  },
  {
    id: 'sea', name: 'Black Water', place: 'Offshore', seed: 48, width: 7000, quota: 17,
    brief: 'Hostages held on oil rigs in a storm. Do not touch the water.',
    sky: ['#0f1d26', '#3b626c', '#b9c9ae'], haze: '#8fa9a2', sun: ['#eaf2d8', .5, 230, 34],
    ground: ['#1f4a55', '#081a22'], turf: '#bfe0d8', ink: '#081319',
    camps: [{ x: 1450, n: 5, y: 400 }, { x: 2500, n: 5, y: 360 }, { x: 5000, n: 6, y: 390 }, { x: 5900, n: 4, y: 340 }, { x: 6700, n: 4, y: 400 }],
    pads: [260, 3500],
    guards: { soldier: 2, aa: 1 }, roam: { boat: 7 },
    air: { every: 12, max: 2, kinds: ['heli', 'jet', 'drone', 'drone'] },
    weather: 'rain', gust: 170, storm: true, night: .25,
    boss: { kind: 'leviathan', name: 'Leviathan destroyer', hp: 420, attacks: ['fan', 'missile', 'shell', 'burst'], pace: 1.35, arena: [3950, 4600] },
    root: 36
  },
  {
    id: 'city', name: 'Last Light', place: 'Ruined city', seed: 59, width: 7600, quota: 21,
    brief: 'Rooftop rescues between burning towers. Everything they have left.',
    sky: ['#120d24', '#4d1d3f', '#e25a2c'], haze: '#a53a30', sun: ['#ffd9a0', .82, 120, 24],
    ground: ['#2c2536', '#0d0a14'], turf: '#6a5a72', ink: '#0b0811',
    camps: [{ x: 1400, n: 5, y: 380 }, { x: 2500, n: 5 }, { x: 3500, n: 5, y: 320 }, { x: 5000, n: 5, y: 360 }, { x: 6000, n: 4 }, { x: 7100, n: 6, y: 300 }],
    pads: [260, 4250],
    guards: { soldier: 3, aa: 1 }, roam: { tank: 4, sam: 3, soldier: 4 },
    air: { every: 11, max: 3, kinds: ['heli', 'heli', 'jet', 'drone', 'drone'] },
    weather: 'embers', gust: 0, storm: false, night: .45,
    boss: { kind: 'behemoth', name: 'Behemoth war airship', hp: 540, attacks: ['bombs', 'fan', 'drones', 'missile'], pace: 1.3 },
    root: 40
  }
];
const DIFFS = [
  { name: 'Rookie', dmg: .55, lives: 5 },
  { name: 'Pilot', dmg: 1, lives: 3 },
  { name: 'Ace', dmg: 1.5, lives: 2 }
];
