"""Content for the ways to play: combo trials and the story."""
from .combos import ROUTES, read
from .styles import MOVELIST

# name, starting gap, steps as (move, frames to wait after the previous hit). check.py proves that every one connects.
# Five each: the three signature strings, one from the air, and one that carries a string into a special or super.
AIR = {
    'ace': ('From the air', 100, [('jh', 30), ('5h', 8), ('5s', 0)]), 'kage': ('From the bamboo', 120, [('jh', 30), ('5h', 8), ('6s', 0)]),
    'ren': ('Step through', 100, [('jh', 30), ('5h', 0), ('6s', 0)]), 'oyuki': ('Migration', 120, [('jh', 30), ('5l', 8), ('5l', 0), ('5h', 0), ('6s', 0)]),
    'tetsu': ('Falling anvil', 100, [('jh', 30), ('5h', 0), ('6s', 0)]), 'volk': ('Parachute drop', 100, [('jh', 30), ('5h', 8), ('6s', 0)]),
    'shogun': ('From the top floor', 100, [('jh', 30), ('5h', 0), ('6s', 0)]), 'zuri': ('Drop the beat', 120, [('jh', 30), ('5h', 8), ('6s', 0), ('5u', 0)]),
    'coin': ('Long distance', 100, [('jh', 30), ('5h', 0), ('5s', 0)]), 'duke': ('Through the ropes', 100, [('jh', 30), ('5h', 0), ('6s', 0)]),
    'corvo': ('No cure', 100, [('jh', 30), ('5h', 0), ('6s', 0)]), 'safira': ('Sandstorm', 100, [('jh', 30), ('5h', 8), ('6s', 0)]),
    'brine': ('Cast off', 100, [('jh', 30), ('5h', 0), ('6s', 0)]),
}
# name, which string, how many of its steps, how it ends
SHOW = {
    'ace': ('Winch and repeat', 1, 2, ('2s',)), 'kage': ('Seven of me', 0, 4, ('6s', '5u')), 'ren': ('Full moon', 0, 2, ('5u',)), 'oyuki': ('Thin ice', 2, 3, ('6s',)),
    'tetsu': ('Forge fire', 1, 2, ('5u',)), 'volk': ('Full campaign', 1, 2, ('6s',)), 'shogun': ('The whole tower', 1, 2, ('6s',)), 'zuri': ('The whole dance', 0, 2, ('5s', '5u')),
    'coin': ('Screen burn', 0, 3, ('5s',)), 'duke': ('Down for ten', 0, 3, ('5s', '5u')), 'corvo': ('Second opinion', 1, 2, ('5u',)), 'safira': ('Careful what you wish for', 0, 3, ('5u',)),
    'brine': ('The deep end', 2, 2, ('6s',)),
}
TRIALS = {c: [(title, 36, [(k, 0) for k in keys]) for title, keys in MOVELIST[c]] + [AIR[c], (SHOW[c][0], 36, [(k, 0) for k in (*MOVELIST[c][SHOW[c][1]][1][:SHOW[c][2]], *SHOW[c][3])])] for c in MOVELIST}
for _c, _levels in ROUTES.items():                          # five basic, five advanced, five expert
    TRIALS[_c] += [read(*r) for _l in _levels for r in _l]
KEYNAMES = {'5l': 'J', '2l': 'down + J', '5h': 'K', '2h': 'down + K', 'jl': 'jump, J', 'jh': 'jump, K', '5s': 'L', '6s': 'forward + L', '2s': 'down + L', 'js': 'air L', '5u': 'I', 't': 'U'}

# who you play, against whom, where, title, special rule (text, options), lines before, lines after. A line is (who, words).
STORY = [
    ('ace', 'kage', 'deck', 'The wrong sky', None,
     [('ace', 'Rescue One to deck. I flew into one cloud and came out over a castle. Then it was a carrier again.'), ('ace', 'And there is somebody on my landing pad. He appears to be made of squares.'), ('kage', 'You are very smooth. It is unsettling. Where is my castle?')],
     [('ace', 'All right, all right. You are real. Strange resolution, though.'), ('kage', 'This morning I was half of a man. Then the sky tore, and the other half stayed on the far side.'), ('ace', 'Missing person? That I can work with. Get in.')]),
    ('kage', 'ren', 'castle', 'My other half', None,
     [('kage', 'There. On the roof. That is me.'), ('ren', 'A thief in the shape of my own shadow. We were one body until today. Which of us was cast out?'), ('kage', 'You always did have to be hit before you would listen.')],
     [('ren', 'Yes. That is how I fight when I am in a hurry. You are me.'), ('kage', 'Something pulled us apart to see how we worked. It is wearing pieces of both of us.'), ('ren', 'Then it knows our techniques. It does not know why we use them.')]),
    ('ren', 'glitch', 'bamboo', 'Bad copy', ('One round only', dict(need=1)),
     [('ren', 'Show me your face.'), ('glitch', 'WH1CH 0NE? I HAVE Y0URS. I HAVE H1S. I AM ST1LL C0LLECT1NG.'), ('ren', 'Then collect this.')],
     [('glitch', 'S4VED. THANK Y0U F0R THE DATA.'), ('ren', 'It lost on purpose. It was taking notes.')]),
    ('oyuki', 'ace', 'lake', 'No landing', ('Ace starts with a full bar', dict(meter=(0, 100))),
     [('oyuki', 'This lake has been quiet for four hundred years. You have been here one minute.'), ('ace', 'Ma\'am, I need to put down before the rotor ices up.'), ('oyuki', 'You may put down when I have put you down.')],
     [('ace', 'Fine! Fine. I will park on the shore.'), ('oyuki', 'You are not my enemy. But the ice is showing me stages I have never stood on. What did you bring here?'), ('ace', 'Nothing. It followed me.')]),
    ('ace', 'volk', 'base', 'Old enemy', None,
     [('ace', 'Oyuki said to look for a smith. My radio says to look behind me.'), ('volk', 'Rescue One. Eleven years I have been trying to shoot you down, and today you park in my base.'), ('ace', 'Not now, Commander. The sky is broken.'), ('volk', 'I saw. I thought it was one of yours.')],
     [('volk', 'Hm. You fight better without the helicopter.'), ('ace', 'Truce? Until the sky is fixed?'), ('volk', 'Until the sky is fixed. Then I want my eleven years back.')]),
    ('tetsu', 'oyuki', 'forge', 'A blade for both', None,
     [('oyuki', 'Smith. I need steel that will cut in two worlds.'), ('tetsu', 'Hah. Everyone wants the impossible one. Prove you can stand near the fire.'), ('oyuki', 'I am told you test customers by hitting them.')],
     [('tetsu', 'Good. You bend and you come back. That is what steel does.'), ('tetsu', 'Two worlds means two metals. Bring me the samurai\'s edge and the ninja\'s point.')]),
    ('kage', 'tetsu', 'forge', 'Payment in advance', ('Win each round in 40 seconds', dict(clock=40, survive=False)),
     [('tetsu', 'You are the point? You are eight pixels wide.'), ('kage', 'I need the hammer. Only for a moment.'), ('tetsu', 'Nobody touches the hammer. You have until the metal cools.')],
     [('tetsu', 'Quick hands. Keep the hammer steady while I strike.'), ('kage', 'It is heavy.'), ('tetsu', 'It is in more colours than you are used to.')]),
    ('zuri', 'coin', 'hall', 'Player two', ('Both start with a full bar', dict(meter=(100, 100))),
     [('zuri', 'I was dancing on a beach. I turned around once, and the beach was a carpet.'), ('coin', 'WELCOME, PLAYER TWO. Sorry. Habit. Something is eating my games. It starts with the characters.'), ('zuri', 'And where does it go when it is full?'), ('coin', 'To the next cabinet. Beat me first, please. I only trust high scores.')],
     [('coin', 'New record! Enter your initials.'), ('zuri', 'Z, U, R. Now tell me how to beat it.'), ('coin', 'It learns every pattern it sees. So do not have one.'), ('zuri', 'Oh, I can teach people that.')]),
    ('ace', 'glitch', 'void', 'Hold the door', ('Stay alive for 45 seconds', dict(need=1, clock=45, survive=True)),
     [('ace', 'The tear is right above the forge. If it comes through now, there is no sword.'), ('glitch', 'RESCUE P1L0T. N0B0DY RESCUES Y0U.'), ('ace', 'I only have to be annoying for forty-five seconds. I have trained for this all my life.')],
     [('ace', 'Rescue One to forge. Please say you are done.'), ('tetsu', 'It is done. Get out of there.')]),
    ('ren', 'oyuki', 'lake', 'The last lesson', ('Both start with half health', dict(hp=(.5, .5))),
     [('oyuki', 'You will not beat it by being faster. It has your speed already.'), ('ren', 'Then teach me what it has not seen.'), ('oyuki', 'Be hurt, and stay calm. That it cannot copy.')],
     [('ren', 'I stopped thinking about which half I was.'), ('oyuki', 'Good. Now go and find the other one. And hold on to each other this time.')]),
    ('kage', 'shogun', 'keep', 'Eight floors up', ('The Shogun starts with a full bar', dict(meter=(0, 100))),
     [('shogun', 'So the thief comes to the front door this time.'), ('kage', 'The tear opens from your roof. Let us through.'), ('shogun', 'A door to every world, above my own house. Why would I ever let that close?')],
     [('shogun', 'I held it for one night. It showed me a thousand towers, and me at the bottom of every one.'), ('kage', 'It shows everyone that.'), ('shogun', 'Then go up. Close it. And wipe your feet.')]),
    ('volk', 'glitch', 'base', 'Covering fire', ('Stay alive for 40 seconds', dict(need=1, clock=40, survive=True, meter=(100, 0))),
     [('volk', 'All batteries, listen. For once we are not shooting at the helicopter.'), ('glitch', 'C0MMANDER. Y0U L0SE 1N EVERY VERS10N.'), ('volk', 'Then I have had a great deal of practice. Fire!')],
     [('volk', 'Rescue One, your road is open. Do not make me say good luck.'), ('ace', 'Copy that, Commander. You just did.')]),
    ('oyuki', 'glitch', 'void', 'Break its rhythm', ('You start with two bars', dict(meter=(200, 100))),
     [('glitch', 'HER0N. L0ADING. HER0N. L0ADING.'), ('oyuki', 'You move like a room full of people all talking at once.'), ('oyuki', 'I will be the silence.')],
     [('glitch', 'ERR0R. T00 MANY. T00 MANY 0F ME.'), ('oyuki', 'It is coming apart. Now, both of you! Together!')]),
    ('twin', 'glitch', 'void', 'Twin Spirit', ('Down + throw (U) changes between Ren and Kage. Glitch starts with a full bar', dict(meter=(100, 100))),
     [('ren', 'One body.'), ('kage', 'Two ways to see.'), ('glitch', 'Y0U ARE A B1T DEPTH ERR0R.'), ('ren', 'No. We are a choice.')],
     [('glitch', 'WHAT D0 1 L00K L1KE WHEN N0B0DY 1S HERE T0 C0PY?'), ('kage', 'We asked ourselves the same thing. You find out by waiting.'), ('ace', 'Sky is closing! Anybody who lives on the other side, now is the time!'), ('volk', 'My ceasefire ends at dawn. Move!'), ('coin', 'GAME CLEAR. Oh, I have waited thirty years to say that.'), ('tetsu', 'Take the sword. Bring it back sharp.'), ('oyuki', 'The lake is quiet again. You may all visit. One at a time.'), ('ren', 'Which of us goes home?'), ('kage', 'Both. We take turns. Press the button.')]),
]
OLD_CHAPTERS = (0, 1, 2, 3, 5, 6, 8, 9, 12, 13)             # where the first edition's ten chapters are now
COUNT = sum(map(len, TRIALS.values()))
