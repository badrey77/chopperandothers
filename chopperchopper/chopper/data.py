"""All tunable game data: choppers, threats, missions and difficulty."""

H = 540             # world height in units; both graphics modes show the same 960 x 540 view
VIEW = 960
STEP = 8            # terrain sample spacing
WATER = 484         # sea level

# speed and armor are multipliers; gun is damage per hit.
# weapon: 'guided' = one homing missile, 'rockets' = a salvo of three that fly straight.
CHOPPERS = [
    dict(id='blackhawk', nation='USA', name='UH-60 Black Hawk', role='All-rounder', speed=1.0, armor=1.05, seats=10, gun=1.0, weapon='guided', missiles=7, bombs=8),
    dict(id='apache', nation='USA', name='AH-64 Apache', role='Tank hunter', speed=1.02, armor=1.15, seats=6, gun=1.5, weapon='guided', missiles=14, bombs=4),
    dict(id='tiger', nation='EUROPE', name='EC665 Tiger', role='Agile gunship', speed=1.16, armor=.9, seats=6, gun=1.35, weapon='guided', missiles=10, bombs=6),
    dict(id='nh90', nation='EUROPE', name='NH90', role='Troop carrier', speed=.96, armor=1.1, seats=14, gun=.85, weapon='guided', missiles=5, bombs=8),
    dict(id='hind', nation='USSR', name='Mi-24 Hind', role='Flying tank', speed=.9, armor=1.45, seats=8, gun=1.25, weapon='rockets', missiles=12, bombs=10),
    dict(id='mi8', nation='USSR', name='Mi-8 Hip', role='Heavy lifter', speed=.84, armor=1.3, seats=16, gun=.85, weapon='rockets', missiles=8, bombs=14),
    dict(id='lynx', nation='UK', name='Westland Lynx', role='Speed record holder', speed=1.26, armor=.85, seats=8, gun=.95, weapon='guided', missiles=8, bombs=6),
    dict(id='ninja', nation='JAPAN', name='OH-1 Ninja', role='Small and hard to hit', speed=1.2, armor=.8, seats=5, gun=1.1, weapon='guided', missiles=9, bombs=5, size=.78),
]

# hp, pts, range, cool (seconds between attacks), r (half width), cy (centre above ground), speed, air
FOES = {
    'soldier':   dict(hp=1, pts=50, range=430, cool=1.7, r=12, cy=-12, speed=26),
    'rpg':       dict(hp=1, pts=100, range=470, cool=3.4, r=12, cy=-12, speed=18),
    'technical': dict(hp=5, pts=200, range=520, cool=1.9, r=30, cy=-16, speed=125),
    'tank':      dict(hp=14, pts=300, range=620, cool=3.1, r=30, cy=-18, speed=22),
    'aa':        dict(hp=9, pts=250, range=640, cool=2.3, r=22, cy=-14),
    'sam':       dict(hp=8, pts=350, range=760, cool=5.2, r=30, cy=-16, speed=14),
    'grad':      dict(hp=9, pts=350, range=820, cool=6.5, r=34, cy=-18, speed=12),
    'mortar':    dict(hp=3, pts=200, range=560, cool=3.6, r=16, cy=-8),
    'bunker':    dict(hp=26, pts=400, range=520, cool=2.4, r=38, cy=-14),
    'tower':     dict(hp=7, pts=250, range=600, cool=3.8, r=18, cy=-66),
    'radar':     dict(hp=8, pts=400, range=0, cool=9, r=24, cy=-26),
    'mine':      dict(hp=1, pts=75, range=0, cool=9, r=9, cy=-4),
    'boat':      dict(hp=13, pts=300, range=600, cool=2.6, r=40, cy=-12, speed=34),
    'sub':       dict(hp=12, pts=450, range=720, cool=9, r=52, cy=-10),
    'heli':      dict(hp=11, pts=400, range=900, cool=2.2, r=32, cy=0, air=True),
    'jet':       dict(hp=7, pts=500, range=2000, cool=.32, r=34, cy=0, air=True),
    'drone':     dict(hp=2, pts=120, range=2000, cool=9, r=16, cy=0, air=True),
    'boss':      dict(hp=1, pts=5000, range=1100, cool=2, r=80, cy=-45),
}
BOSS_SIZE = {'warhog': (88, -45), 'scarab': (88, -45), 'kestrel': (82, 0), 'leviathan': (150, -40), 'behemoth': (150, 0)}
RADAR_REACH = 1100      # a working radar makes AA, SAM and Grad crews within this distance fire faster

# camps: (x, hostages, roof or deck height or None). guards stand near every camp; roam is spread along the map.
LEVELS = [
    dict(id='jungle', name='Green Hell', place='Jungle', seed=11, width=5600, quota=10,
         brief='Riflemen, RPGs and mortar pits under the canopy. Watch for mines.',
         camps=[(1650, 5, None), (3250, 5, None), (4900, 6, None)], pads=[260],
         guards=dict(soldier=2, mine=1), roam=dict(soldier=4, rpg=3, technical=2, mortar=2, tower=2, tank=1),
         air=dict(every=18, max=1, kinds=['heli', 'drone']), weather='rain', gust=0, storm=True,
         boss=dict(kind='warhog', name='Warhog siege tank', hp=210, attacks=['shell', 'burst'], pace=1.9), root=45),
    dict(id='desert', name='Scorched Mile', place='Desert', seed=27, width=6400, quota=14,
         brief='Gun trucks chase you through the gusts. Rocket launchers hold the dunes.',
         camps=[(1450, 4, None), (2750, 5, None), (4500, 5, None), (5800, 6, None)], pads=[260, 3620],
         guards=dict(soldier=2, mine=1), roam=dict(technical=4, tank=2, aa=2, grad=2, bunker=2, rpg=3),
         air=dict(every=16, max=2, kinds=['heli', 'jet', 'drone']), weather='dust', gust=230, storm=False,
         boss=dict(kind='scarab', name='Scarab missile crawler', hp=290, attacks=['missile', 'burst', 'shell'], pace=1.7), root=40),
    dict(id='mountain', name='Thin Air', place='Mountain', seed=35, width=6800, quota=16,
         brief='Radar guides the missile trucks. Knock it out first. Beware downdrafts.',
         camps=[(1500, 4, 400), (2650, 5, 330), (4350, 6, 420), (5300, 4, 300), (6350, 5, 390)], pads=[260, 3480],
         guards=dict(soldier=1, rpg=1), roam=dict(radar=2, sam=3, aa=2, mortar=2, bunker=2, tower=2),
         air=dict(every=15, max=2, kinds=['heli', 'heli', 'jet']), weather='snow', gust=150, downdraft=130, storm=False,
         boss=dict(kind='kestrel', name='Kestrel gunship', hp=340, attacks=['burst', 'missile', 'fan'], pace=1.5), root=47),
    dict(id='sea', name='Black Water', place='Offshore', seed=48, width=7000, quota=17,
         brief='Rig rescues in a storm. Submarines surface to fire. Never touch the water.',
         camps=[(1450, 5, 400), (2500, 5, 360), (5000, 6, 390), (5900, 4, 340), (6700, 4, 400)], pads=[260, 3500],
         guards=dict(soldier=1, rpg=1, aa=1), roam=dict(boat=5, sub=3),
         air=dict(every=13, max=2, kinds=['heli', 'jet', 'drone', 'drone']), weather='rain', gust=170, storm=True,
         boss=dict(kind='leviathan', name='Leviathan destroyer', hp=400, attacks=['fan', 'missile', 'shell', 'burst'], pace=1.45, arena=(3950, 4600)), root=38),
    dict(id='city', name='Last Light', place='Ruined city', seed=59, width=7600, quota=21,
         brief='Rooftop rescues over streets full of everything they have left.',
         camps=[(1400, 5, 380), (2500, 5, None), (3500, 5, 320), (5000, 5, 360), (6000, 4, None), (7100, 6, 300)], pads=[260, 4250],
         guards=dict(soldier=2, rpg=1), roam=dict(technical=3, tank=2, sam=2, grad=2, radar=2, bunker=2, tower=2, mortar=2, aa=2),
         air=dict(every=12, max=2, kinds=['heli', 'heli', 'jet', 'drone', 'drone']), weather='embers', gust=0, storm=False,
         boss=dict(kind='behemoth', name='Behemoth war airship', hp=520, attacks=['bombs', 'fan', 'drones', 'missile'], pace=1.35), root=43),
]
DIFFS = [dict(name='Rookie', dmg=.7, lives=5), dict(name='Pilot', dmg=1.4, lives=4), dict(name='Ace', dmg=2.2, lives=3)]
