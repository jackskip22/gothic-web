from .parts import Look

MONO = dict(even=.8, curve=True, point=True, ring='round', full=2.45, more=14, join=False, slit=26, arm=112, left=92, right=1108, top=798, foot=-78)
SOLID = dict(even=.8, arm=104, clear=48, slant=.07, cut=.34, slit=30, left=44, right=956, top=757, foot=2, least=(.6, .36))
LEAN = dict(even=.8, arm=104, clear=48, twig=50, slant=.166, slit=26, left=70, right=1016, top=776, foot=-50)
STYLES = [('Mono', 'GothicWebMono-Light', 1200, Look(v=60, h=60, star=54, lighten=.018, **MONO)), ('Mono', 'GothicWebMono-Regular', 1200, Look(v=77, h=77, star=66, lighten=.028, **MONO)), ('Mono', 'GothicWebMono-SemiBold', 1200, Look(v=107, h=95, star=82, lighten=.036, **MONO)),
          ('Gothic Web', 'GothicWeb-Light', 1000, Look(v=52, h=56, **SOLID)), ('Gothic Web', 'GothicWeb-Regular', 1000, Look(v=66, h=62, **SOLID)), ('Gothic Web', 'GothicWeb-Bold', 1000, Look(v=145, h=75, **SOLID)), ('Gothic Web', 'GothicWeb-Black', 1000, Look(v=188, h=81, **SOLID)),
          ('Edge', 'GothicWebEdge-Regular', 1086, Look(v=214, h=26, cut=0, least=(.9, .34), **LEAN)), ('Blade', 'GothicWebBlade-Regular', 1086, Look(v=38, h=38, cut=0, least=(.9, .7), **LEAN))]
WEIGHTS = {'Light': 300, 'Regular': 400, 'Medium': 500, 'SemiBold': 600, 'Bold': 700, 'Black': 900}
FAMILIES = {}
for _, file, wide, look in STYLES: name, style = file.split('-'); FAMILIES.setdefault(name, dict(wide=wide, looks=[]))['looks'].append((WEIGHTS[style], look))
